"""Kiểm tra đăng nhập trên dữ liệu thử sinh tạm, không sử dụng tài khoản bên ngoài."""
import secrets
import unittest

from login import DemoAccount, CHALLENGE_SECONDS, ENROLL_SECONDS, SESSION_SECONDS
from otp import hotp, totp


class DemoTests(unittest.TestCase):
    def setUp(self):
        self.a = DemoAccount()
        self.now = 1800000000
        self.password = secrets.token_urlsafe(16)

    def call(self, operation, **fields):
        return self.a.process(dict(action="login_" + operation, **fields),
                              self.now, lambda *_: "QR")

    def setup_user(self, mode="totp"):
        reply = self.call("setup", method=mode, password=self.password)
        self.assertEqual(reply["stage"], "enroll")
        self.assertEqual(reply["qr"], "QR")
        return reply["ticket"]

    def activate(self, mode="totp"):
        ticket = self.setup_user(mode)
        key = self.a.factor.key
        code = totp(key, self.now) if mode == "totp" else hotp(key, 0)
        result = self.call("enroll", ticket=ticket, code=code)
        self.assertEqual(result["reason"], "activated")
        return code

    def challenge(self):
        result = self.call("password", user="demo", password=self.password)
        self.assertEqual(result["stage"], "otp")
        self.assertNotIn("qr", result)
        self.assertNotIn("code", result)
        return result["ticket"]

    def enter(self):
        self.activate()
        ticket = self.challenge()
        self.now += 30
        result = self.call("otp", ticket=ticket, code=totp(self.a.factor.key, self.now))
        self.assertEqual(result["stage"], "account")
        self.assertNotEqual(ticket, result["ticket"])
        self.assertNotIn("user", self.call("status", ticket=ticket))
        return result["ticket"]

    def test_setup_guard(self):
        self.assertEqual(self.call("setup", method="totp", password="")["reason"], "length")
        ticket = self.setup_user()
        self.assertEqual(self.call("status")["stage"], "pending")
        self.assertNotIn("qr", self.call("status", ticket=ticket))
        self.assertEqual(self.call("exit", ticket=ticket)["stage"], "setup")
        self.assertIsNone(self.a.factor)

    def test_setup_timeout(self):
        ticket = self.setup_user()
        self.now += ENROLL_SECONDS
        self.assertEqual(self.call("status", ticket=ticket)["stage"], "setup")
        self.assertIsNone(self.a.verifier)

    def test_activation_required(self):
        self.setup_user()
        self.assertNotIn("ticket", self.call("password", user="demo", password=self.password))
        self.assertNotIn("user", self.call("otp"))

    def test_password_required(self):
        self.activate()
        self.assertNotIn("qr", self.call("setup", method="hotp", password=self.password))
        self.assertNotIn("user", self.call("otp", code=totp(self.a.factor.key, self.now+30)))
        self.assertEqual(self.call("password", user="other", password=self.password)["reason"], "credentials")
        self.assertEqual(self.call("password", user="demo", password=self.password+"x")["reason"], "credentials")

    def test_password_cooldown(self):
        self.activate()
        for _ in range(5):
            result = self.call("password", user="demo", password=self.password+"x")
        self.assertEqual(result["wait"], 30)
        self.assertNotIn("ticket", self.call("password", user="demo", password=self.password))
        self.now += 30
        self.challenge()

    def test_challenge_timeout(self):
        self.activate()
        ticket = self.challenge()
        self.now += CHALLENGE_SECONDS
        r = self.call("otp", ticket=ticket, code=totp(self.a.factor.key, self.now))
        self.assertEqual(r["reason"], "expired")

    def test_hotp(self):
        code = self.activate("hotp")
        ticket = self.challenge()
        self.assertEqual(self.call("otp", ticket=ticket, code=code)["reason"], "invalid")
        result = self.call("otp", ticket=ticket, code=hotp(self.a.factor.key, 1))
        self.assertEqual(result["user"], "demo")

    def test_totp_reuse_and_logout(self):
        session = self.enter()
        self.assertEqual(self.call("status", ticket=session)["user"], "demo")
        self.call("exit", ticket=session)
        self.assertNotIn("user", self.call("status", ticket=session))
        ticket = self.challenge()
        self.assertEqual(self.call("otp", ticket=ticket, code=totp(self.a.factor.key, self.now))["reason"], "invalid")

    def test_session_timeout(self):
        ticket = self.enter()
        self.now += SESSION_SECONDS
        self.assertEqual(self.call("status", ticket=ticket)["stage"], "password")

    def test_isolation(self):
        from app import Lab
        lab = Lab()
        lab.account = self.a
        self.activate()
        state = lab.action(dict(mode="totp", action="state"))
        self.assertNotEqual(self.a.label, state["label"])
        key = self.a.factor.key
        lab.action(dict(mode="totp", action="demo", label=state["label"]))
        self.assertEqual(self.a.factor.key, key)
        self.assertNotEqual(lab.profiles["totp"].token.key, key)

    def test_strict_totp_enrollment(self):
        ticket = self.setup_user()
        key = self.a.factor.key
        t = self.now
        self.now += 30
        for stamp in [t, t+60]:
            denied = self.call("enroll", ticket=ticket, code=totp(key, stamp))
            self.assertEqual(denied["reason"], "invalid")
            self.assertFalse(self.a.active)
        self.assertEqual(self.call("enroll", ticket=ticket, code=totp(key,self.now))["reason"], "activated")

    def test_totp_submitted_after_rollover(self):
        self.activate()
        ticket = self.challenge()
        self.now += 59
        entered = totp(self.a.factor.key, self.now)
        self.now += 1
        result = self.call("otp", ticket=ticket, code=entered)
        self.assertEqual(result["reason"], "invalid")
        self.assertEqual(result["stage"], "otp")
        self.assertFalse(self.a.session)
        fresh = totp(self.a.factor.key, self.now)
        self.assertEqual(self.call("otp", ticket=ticket, code=fresh)["stage"], "account")

    def test_totp_last_second(self):
        self.activate()
        ticket = self.challenge()
        self.now += 59
        self.assertEqual(self.call("otp",ticket=ticket,code=totp(self.a.factor.key,self.now))["stage"], "account")

    def test_hotp_enroll_resync(self):
        ticket = self.setup_user("hotp")
        key = self.a.factor.key
        a, b, c = [hotp(key, n) for n in (10, 11, 12)]
        self.assertEqual(self.call("enroll", ticket=ticket, code=a)["reason"], "invalid")
        self.assertEqual(self.call("enroll", ticket=ticket, code=a, next_code=c)["reason"], "invalid")
        self.assertEqual(self.a.factor.last, -1)
        self.assertEqual(self.call("enroll", ticket=ticket, code=a, next_code=b)["reason"], "activated")
        self.assertEqual(self.a.factor.last, 11)
        challenge = self.challenge()
        self.assertEqual(self.call("otp", ticket=challenge, code=b)["reason"], "invalid")
        self.assertEqual(self.call("otp", ticket=challenge, code=a, next_code=b)["reason"], "invalid")
        self.assertEqual(self.call("otp", ticket=challenge, code=c)["stage"], "account")

    def test_hotp_login_resync_and_timeout(self):
        self.activate("hotp")
        ticket = self.challenge()
        key = self.a.factor.key
        a, b = hotp(key, 20), hotp(key, 21)
        self.now += 65
        self.assertEqual(self.call("otp", ticket=ticket, code=a, next_code=b)["stage"], "account")
        self.assertEqual(self.a.factor.last, 21)

    def test_pair_lock_and_range(self):
        ticket = self.setup_user("hotp")
        key = self.a.factor.key
        a, b = hotp(key, 60), hotp(key, 61)
        for _ in range(5):
            r = self.call("enroll", ticket=ticket, code=a, next_code=b)
        self.assertEqual(r["reason"], "locked")
        self.assertEqual(self.call("enroll",ticket=ticket,code=hotp(key,0))["reason"], "locked")
        self.assertFalse(self.a.active)
        self.assertEqual(self.a.factor.last,-1)

    def test_manual_key_only_while_setting_up_hotp(self):
        import base64
        ticket = self.setup_user("hotp")
        self.assertNotIn("manual",self.call("manual"))
        self.assertNotIn("manual",self.call("status",ticket=ticket))
        response=self.call("manual",ticket=ticket)
        self.assertTrue(base64.b32decode(response["manual"]) == self.a.factor.key)
        self.call("enroll",ticket=ticket,code=hotp(self.a.factor.key,0))
        self.assertNotIn("manual",self.call("manual",ticket=ticket))

    def test_totp_does_not_accept_hotp_options(self):
        ticket = self.setup_user("totp")
        self.assertNotIn("manual",self.call("manual",ticket=ticket))
        self.assertEqual(self.call("enroll",ticket=ticket,code=totp(self.a.factor.key,self.now),
                                   next_code=totp(self.a.factor.key,self.now+30))["reason"], "format")
        self.assertFalse(self.a.active)
