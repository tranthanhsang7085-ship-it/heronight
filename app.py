"""Máy chủ học tập một người dùng. Chỉ mở cổng loopback trên máy cá nhân."""
import argparse
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import sys
import threading
import time
import webbrowser

from experiments import experiments, standards
from otp import Token, hotp, totp
from login import DemoAccount

ROOT = Path(__file__).resolve().parent
WHEEL = ROOT / "vendor" / "segno-1.6.6-py3-none-any.whl"
if WHEEL.exists():
    if hashlib.sha256(WHEEL.read_bytes()).hexdigest() != "28c7d081ed0cf935e0411293a465efd4d500704072cdb039778a2ab8736190c7":
        raise SystemExit("Segno package damaged. Extract ZIP again.")
    sys.path.insert(0, str(WHEEL))
import segno

VERSION = "1.1.2"


def make_qr(token, label):
    mode = token.mode
    secret = base64.b32encode(token.key).decode().rstrip("=")
    param = "period=30" if mode == "totp" else "counter=0"
    uri = (f"otpauth://{mode}/A16:{label}?secret={secret}"
           f"&issuer=A16&algorithm=SHA1&digits=6&{param}")
    return segno.make_qr(uri, error="m").png_data_uri(scale=6, border=4)

class Profile:
    def __init__(self, mode, phone=False):
        self.token = Token(mode)
        self.phone = phone
        self.label = mode.upper() + "-" + secrets.token_hex(3).upper()
        self.paired = False
        self.history = []

    def qr(self):
        if not self.phone or self.paired:
            raise ValueError("Không thể hiện lại QR sau khi ghép.")
        return make_qr(self.token, self.label)

    def state(self, now):
        obj = self.token
        data = dict(now=now, label=self.label, phone=self.phone, paired=self.paired,
                    count=obj.last + 1 if obj.mode == "hotp" else None,
                    remaining=max(0, obj.blocked_until - now), history=self.history)
        if not self.phone:
            if obj.mode == "totp":
                data["code"] = totp(obj.key, now)
            else:
                data["code"] = hotp(obj.key, obj.last + 1)
        return data

    def check(self, code, now):
        result = self.token.verify(code, now)
        if result == "ok":
            self.paired = True
        if result != "format":
            self.history.insert(0, [now, self.token.mode.upper(), self.label, result])
            del self.history[100:]
        return result


class Lab:
    def __init__(self):
        self.profiles = {m: Profile(m) for m in ("totp", "hotp")}
        self.account = DemoAccount()
        self.lock = threading.Lock()
        self.csrf = secrets.token_hex(32)

    def action(self, req):
        with self.lock:
            now = int(time.time())
            action = req.get("action")
            mode = req.get("mode")
            if isinstance(action, str) and action.startswith("login_"):
                result = self.account.process(req, now, make_qr)
                # Đồng hồ hiển thị và phép kiểm tra OTP dùng cùng mốc Unix.
                result["server_ms"] = time.time_ns() // 1_000_000
                return result
            if action == "rfc":
                return {"rows": standards(), "now": now}
            if action == "run":
                return experiments(req.get("n"), now)
            if mode not in ("totp", "hotp"):
                raise ValueError("Chế độ không hợp lệ.")
            p = self.profiles[mode]
            extra = {}
            if action != "state" and req.get("label") != p.label:
                raise ValueError("Phiên đã đổi. Hãy tải lại trang.")
            if action == "verify":
                extra["result"] = p.check(req.get("code"), now)
            elif action in ("phone", "demo"):
                # Mỗi lần chuyển nguồn tạo khóa mới, tách hẳn khỏi bộ sinh minh họa.
                p = Profile(mode, action == "phone")
                if p.phone:
                    extra["qr"] = p.qr()
                self.profiles[mode] = p
            elif action == "qr":
                extra["qr"] = p.qr()
            elif action != "state":
                raise ValueError("Thao tác không hợp lệ.")
            return {**p.state(now), **extra}


ASSETS = {"/login.js": ("login.js", "text/javascript"), "/charts.js": ("charts.js", "text/javascript"),
          "/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
          "/main.js": ("main.js", "text/javascript"), "/mark.svg": ("mark.svg", "image/svg+xml")}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(8)

    def reply(self, data, status=200, kind="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(data)

    def host_ok(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        if not self.host_ok() or self.path not in ASSETS:
            return self.reply({}, 404)
        name, kind = ASSETS[self.path]
        data = (ROOT / "web" / name).read_bytes()
        if self.path == "/":
            data = data.replace(b"__TOKEN__", self.server.lab.csrf.encode())
        self.reply(data, kind=kind)

    def do_POST(self):
        if (not self.host_ok() or self.path != "/api"
                or self.headers.get("Origin") != f"http://127.0.0.1:{self.server.server_port}"
                or self.headers.get("X-Lab") != self.server.lab.csrf
                or self.headers.get_content_type() != "application/json"):
            return self.reply({"error": "Hãy mở lại trang từ cửa sổ Python."}, 403)
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 1024:
                return self.reply({}, 413)
            body = json.loads(self.rfile.read(length).decode())
            if not isinstance(body, dict):
                raise ValueError()
            result = self.server.lab.action(body)
        except (ValueError, RecursionError):
            return self.reply({"error": "Yêu cầu không hợp lệ hoặc phiên đã đổi. Hãy tải lại trang."}, 400)
        self.reply(result)


def serve():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.lab = Lab()
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"A16 OTP Lab {VERSION} | {url} | Ctrl+C to stop", flush=True)
        if not args.no_browser:
            threading.Timer(0.5, webbrowser.open, args=(url,)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    serve()
