"""Đăng nhập thử cho một tài khoản cục bộ, độc lập với thẻ Xác thực."""
import base64
import hashlib
import hmac
import secrets
from otp import PERIOD, Token

ENROLL_SECONDS = 180
CHALLENGE_SECONDS = 120
SESSION_SECONDS = 600
USER = "demo"


def password_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600_000)


def same_token(expected, provided):
    return bool(expected) and isinstance(provided, str) and provided.isascii() and hmac.compare_digest(
        expected, provided
    )


class DemoAccount:
    """Một tiến trình giữ một tài khoản. Lab.lock tuần tự hóa mọi chuyển trạng thái."""

    def __init__(self):
        self.active = False
        self.factor = None
        self.enrollment = self.challenge = self.session = None
        self.expire_enroll = self.expire_challenge = self.expire_session = 0
        self.failed = self.lock_until = 0
        self.salt = self.verifier = None
        self.label = None

    def _expire(self, now):
        if self.enrollment and now >= self.expire_enroll:
            self.__init__()
        if now >= self.expire_challenge:
            self.challenge = None
        if now >= self.expire_session:
            self.session = None

    def _public(self, reason=""):
        return {"stage": "password" if self.active else "setup", "reason": reason}

    def _otp_step(self, stage, now, reason=""):
        deadline = self.expire_enroll if stage == "enroll" else self.expire_challenge
        wait = max(0, self.factor.blocked_until - now)
        change = 0
        if self.factor.mode == "totp":
            change = max(0, (self.factor.last + 1) * PERIOD - now)
        return dict(stage=stage, ttl=deadline-now, source=self.label,
                    method=self.factor.mode, period=PERIOD if self.factor.mode=="totp" else None,
                    wait=wait, change=change, reason=reason)

    def _verify(self, req, now):
        # Cả ghép và đăng nhập đều kiểm tra lại ở thời điểm máy chủ xử lý.
        # Chỉ phòng thực nghiệm và thẻ Xác thực mới cho phép cửa sổ ±1.
        if "next_code" in req:
            if self.factor.mode != "hotp":
                return "format"
            return self.factor.resync_hotp(req.get("code"), req["next_code"], now)
        return self.factor.verify(req.get("code"), now, window=0)

    def process(self, req, now, make_qr):
        self._expire(now)
        action = req["action"]
        ticket = req.get("ticket")
        if action == "login_status":
            if same_token(self.session, ticket):
                return {"stage": "account", "user": USER, "source": self.label,
                        "since": self.expire_session - SESSION_SECONDS,
                        "ttl": self.expire_session-now}
            if same_token(self.challenge, ticket):
                return self._otp_step("otp", now)
            if same_token(self.enrollment, ticket):
                return self._otp_step("enroll", now)
            if self.enrollment:
                return {"stage": "pending", "ttl": self.expire_enroll-now}
            return self._public("expired" if ticket else "")

        if action == "login_setup":
            if self.active or self.enrollment:
                return self.process({"action": "login_status"}, now, make_qr)
            mode, password = req.get("method"), req.get("password")
            if mode not in ("totp", "hotp") or not isinstance(password, str) or not (
                    8 <= len(password) <= 64 and password.strip()):
                return self._public("length")
            factor = Token(mode)
            label = "LOGIN-" + mode.upper() + "-" + secrets.token_hex(2).upper()
            qr = make_qr(factor, label)
            salt = secrets.token_bytes(16)
            self.verifier = password_hash(password, salt)
            self.salt, self.label, self.factor = salt, label, factor
            self.enrollment = secrets.token_urlsafe(32)
            self.expire_enroll = now + ENROLL_SECONDS
            return dict(self._otp_step("enroll", now), ticket=self.enrollment, qr=qr)

        # Phương án thủ công chỉ cho chính tab đang ghép HOTP, trước khi kích hoạt.
        if (action == "login_manual" and same_token(self.enrollment, ticket)
                and self.factor.mode == "hotp"):
            return {"manual": base64.b32encode(self.factor.key).decode("ascii").rstrip("=")}

        if action == "login_enroll" and same_token(self.enrollment, ticket):
            result = self._verify(req, now)
            if result != "ok":
                return self._otp_step("enroll", now, result)
            self.active = True
            self.enrollment = None
            return self._public("activated")

        if action == "login_password" and self.active:
            if now < self.lock_until:
                return dict(self._public("locked"), wait=self.lock_until-now)
            password = req.get("password")
            valid = isinstance(password, str) and 0 < len(password) <= 64
            candidate = password_hash(password if valid else "", self.salt)
            if not (hmac.compare_digest(candidate, self.verifier) and valid and req.get("user")==USER):
                self.failed += 1
                if self.failed >= 5:
                    self.failed = 0
                    self.lock_until = now + 30
                    return dict(self._public("locked"), wait=30)
                return self._public("credentials")
            self.failed = 0
            self.challenge = secrets.token_urlsafe(32)
            self.expire_challenge = now + CHALLENGE_SECONDS
            return dict(self._otp_step("otp", now), ticket=self.challenge)

        if action == "login_otp" and same_token(self.challenge, ticket):
            result = self._verify(req, now)
            if result != "ok":
                return self._otp_step("otp", now, result)
            self.challenge = None
            self.session = secrets.token_urlsafe(32)
            self.expire_session = now + SESSION_SECONDS
            return dict(self.process({"action":"login_status", "ticket":self.session}, now, make_qr),
                        ticket=self.session)

        if action == "login_exit":
            if same_token(self.enrollment, ticket):
                self.__init__()
            elif same_token(self.challenge, ticket):
                self.challenge = None
            elif same_token(self.session, ticket):
                self.session = None
            return self._public("signed_out" if self.active else "")
        return self._public("expired")
