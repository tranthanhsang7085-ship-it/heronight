import concurrent.futures
import json
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from app import Lab, Profile, Handler, ThreadingHTTPServer
from otp import Token, hotp, totp
from experiments import experiments, standards, RFC_SAMPLE


class Tests(unittest.TestCase):
    def test_all_vectors(self):
        cases = standards()
        self.assertEqual(len(cases), 28)
        for m, h, tick, expected, actual, _ in cases:
            with self.subTest(mode=m, hash=h, index=tick):
                self.assertEqual(expected, actual)

    def test_boundary(self):
        self.assertEqual(totp(RFC_SAMPLE, 29), hotp(RFC_SAMPLE, 0))
        self.assertEqual(totp(RFC_SAMPLE, 30), hotp(RFC_SAMPLE, 1))

    def test_format(self):
        for code in (None, 123456, "", "１２３４５６", [], "12345", "1234567", "12345a"):
            self.assertEqual(Token("totp").verify(code, 60), "format")

    def test_reuse(self):
        token = Token("totp", RFC_SAMPLE)
        code = totp(RFC_SAMPLE, 600)
        self.assertEqual(token.verify(code, 600), "ok")
        self.assertEqual(token.verify(code, 600), "invalid")
        self.assertEqual(token.verify(code, 630), "invalid")
        self.assertEqual(token.verify(totp(RFC_SAMPLE, 630), 630), "ok")

    def test_drift(self):
        for d, ok in ((-60, False), (-30, True), (0, True), (30, True), (60, False)):
            t = Token("totp", RFC_SAMPLE)
            self.assertEqual(t.verify(totp(t.key, 600 + d), 600) == "ok", ok)

    def test_counter(self):
        t = Token("hotp", RFC_SAMPLE)
        for index, result in ((0, "ok"), (0, "invalid"), (6, "invalid"), (5, "ok"), (4, "invalid")):
            self.assertEqual(t.verify(hotp(t.key, index), 100), result)

    def test_lock(self):
        t = Token("hotp", RFC_SAMPLE)
        for _ in range(4):
            self.assertEqual(t.verify("000000", 60), "invalid")
        self.assertEqual(t.verify("000000", 60), "locked")
        self.assertEqual(t.verify("755224", 89), "locked")
        self.assertEqual(t.verify("755224", 90), "ok")

    def test_no_phone_code_or_key_in_state(self):
        for m in ("totp", "hotp"):
            p = Profile(m, True)
            self.assertTrue(p.qr().startswith("data:image/png"))
            self.assertNotIn("code", p.state(45))
            self.assertNotIn("key", p.state(45))
            self.assertEqual(p.check(hotp(p.token.key, int(m=="totp")), 45), "ok")
            with self.assertRaises(ValueError):
                p.qr()

    def test_new_session(self):
        lab = Lab()
        req = dict(mode="hotp", action="state")
        a = lab.action(req)
        req.update(label=a["label"], action="phone")
        b = lab.action(req)
        self.assertNotEqual(a["label"], b["label"])
        self.assertNotIn("code", b)
        with self.assertRaises(ValueError):
            lab.action(req)

    def test_concurrent_submission(self):
        lab = Lab()
        data = lab.action(dict(mode="hotp", action="state"))
        body = dict(mode="hotp", action="verify", label=data["label"], code=data["code"])
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            results = list(pool.map(lab.action, [body, body]))
        self.assertCountEqual([r["result"] for r in results], ["ok","invalid"])

    def test_experiments(self):
        x = experiments(30, 1200)
        self.assertEqual(len(x["drift"]), 11)
        self.assertEqual(x["drift"][5], [0, 30, 30, 30])
        for m, n, first, before, after in x["reuse"]:
            self.assertEqual((n, first, before), (30, 30, 30))
            self.assertEqual(after, 0)
        for n in (True, -1, 1000000, "30"):
            with self.assertRaises(ValueError):
                experiments(n, 1200)

    def test_http(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            server.lab = Lab()
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                origin = f"http://127.0.0.1:{server.server_port}"
                with urlopen(origin) as r:
                    self.assertEqual(r.headers["Cache-Control"], "no-store")
                    self.assertIn(server.lab.csrf.encode(), r.read())
                def post(headers, body):
                    return urlopen(Request(origin + "/api", body, headers))
                for headers in ({}, {"Origin":"https://example.com", "X-Lab":server.lab.csrf, "Content-Type":"application/json"}):
                    with self.assertRaises(HTTPError) as e:
                        post(headers, b'{}')
                    self.assertEqual(e.exception.code, 403)
                headers = {"Origin":origin,"Content-Type":"application/json","X-Lab":server.lab.csrf}
                with post(headers, b'{"action":"state","mode":"totp"}') as r:
                    self.assertEqual(len(json.load(r)["code"]), 6)
                for bad in (b'null', b'{', b'{}', b'0'*1100):
                    with self.assertRaises(HTTPError):
                        post(headers, bad)
            finally:
                server.shutdown()


if __name__ == "__main__":
    unittest.main()
