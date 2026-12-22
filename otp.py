"""A16 — mã dùng một lần. Tầng này không phụ thuộc giao diện hay máy chủ."""
from dataclasses import dataclass, field
import hmac
import re
import secrets

PERIOD = 30
RESYNC_POSITIONS = 50


def hotp(key: bytes, counter: int, digits=6, digest="sha1") -> str:
    """RFC 4226 §5.3. HMAC do thư viện chuẩn Python thực hiện."""
    message = counter.to_bytes(8, "big")
    mac = hmac.digest(key, message, digest)
    start = mac[-1] & 15
    value = int.from_bytes(mac[start:start + 4], "big") & 0x7fffffff
    return str(value % (10 ** digits)).zfill(digits)


def totp(key: bytes, timestamp: int, digits=6, digest="sha1") -> str:
    """RFC 6238 §4.2, T0 = 0, bước 30 giây."""
    return hotp(key, timestamp // PERIOD, digits, digest)


def valid_code(code):
    return isinstance(code, str) and re.fullmatch("[0-9]{6}", code) is not None


@dataclass
class Token:
    mode: str
    key: bytes = field(default_factory=lambda: secrets.token_bytes(20), repr=False)
    last: int = -1  # bước thời gian hoặc bộ đếm đã chấp nhận gần nhất
    failures: int = 0
    blocked_until: int = 0

    def verify(self, code, now, window=1):
        """Gọi trong vùng khóa của ứng dụng. Không chấp nhận lùi bộ đếm."""
        if now < self.blocked_until:
            return "locked"
        if not valid_code(code):
            return "format"
        if self.mode == "totp":
            step = now // PERIOD
            candidates = range(max(0, step - window), step + window + 1)
        elif self.mode == "hotp":
            # Cho phép thiết bị sinh trước tối đa 4 mã.
            candidates = range(max(0, self.last), self.last + 6)
        else:
            raise ValueError("Unknown token")
        matches = [i for i in candidates if hmac.compare_digest(hotp(self.key, i), code)]
        if matches and min(matches) > self.last:
            self.last = max(matches)
            self.failures = 0
            return "ok"
        return self._failure(now)

    def resync_hotp(self, first, second, now):
        """RFC 4226 §7.4. Xác nhận hai mã liên tiếp, không thay đổi cửa sổ một mã."""
        if self.mode != "hotp":
            raise ValueError("HOTP required")
        if now < self.blocked_until:
            return "locked"
        if not valid_code(first) or not valid_code(second):
            return "format"
        # Không lùi bộ đếm. Hai mã phải thuộc cùng một cặp duy nhất.
        start = self.last + 1
        previous = hotp(self.key, start)
        matches = []
        for i in range(start + 1, start + 1 + RESYNC_POSITIONS):
            current = hotp(self.key, i)
            if hmac.compare_digest(previous, first) & hmac.compare_digest(current, second):
                matches.append(i)
            previous = current
        if len(matches) == 1 and not hmac.compare_digest(first, second):
            self.last = matches[0]
            self.failures = 0
            return "ok"
        return self._failure(now)

    def _failure(self, now):
        self.failures += 1
        if self.failures >= 5:
            self.failures = 0
            self.blocked_until = now + 30
            return "locked"
        return "invalid"
