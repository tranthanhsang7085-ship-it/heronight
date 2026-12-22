"""Bộ đối chiếu công khai và thí nghiệm độc lập, không nhận khóa/mã của người dùng."""
from datetime import datetime, timezone
import secrets
from otp import PERIOD, Token, hotp, totp

# Dữ liệu mẫu công khai, không phải khóa dùng để ghép thiết bị.
RFC_SAMPLE = b"1234567890" * 2
HOTP_CASES = "755224 287082 359152 969429 338314 254676 287922 162583 399871 520489".split()
TOTP_CASES = [
    (59, "94287082", "46119246", "90693936"),
    (1111111109, "07081804", "68084774", "25091201"),
    (1111111111, "14050471", "67062674", "99943326"),
    (1234567890, "89005924", "91819424", "93441116"),
    (2000000000, "69279037", "90698825", "38618901"),
    (20000000000, "65353130", "77737706", "47863826"),
]


def standards():
    rows = []
    for c, expected in enumerate(HOTP_CASES):
        actual = hotp(RFC_SAMPLE, c)
        rows.append(["HOTP", "SHA-1", c, expected, actual, actual == expected])
    for t, *expected_codes in TOTP_CASES:
        for digest, size, expected in zip(("sha1", "sha256", "sha512"), (20, 32, 64), expected_codes):
            key = (RFC_SAMPLE * 4)[:size]
            actual = totp(key, t, 8, digest)
            rows.append(["TOTP", digest.upper().replace("SHA","SHA-"), t, expected, actual, actual == expected])
    return rows


def experiments(n, now):
    """Cùng một cặp thời điểm và khóa cho 2 chính sách của mỗi lần thử."""
    if type(n) is not int or n not in (10, 30, 60, 120):
        raise ValueError("Số lượt không hợp lệ")
    start = now - now % PERIOD
    rows = []
    for delta in (-90, -60, -45, -30, -15, 0, 15, 30, 45, 60, 90):
        strict = tolerant = 0
        for i in range(n):
            t = start + (i * PERIOD // n)
            key = secrets.token_bytes(20)
            code = totp(key, t + delta)
            strict += Token("totp", key).verify(code, t, 0) == "ok"
            tolerant += Token("totp", key).verify(code, t, 1) == "ok"
        rows.append([delta, n, strict, tolerant])
    replay = []
    for mode in ("totp", "hotp"):
        before = after = first = 0
        for i in range(n):
            t = start + i % PERIOD
            token = Token(mode)
            index = t // PERIOD if mode == "totp" else 0
            sample = hotp(token.key, index)
            # Đối chứng không lưu trạng thái, chỉ tồn tại trong thí nghiệm này.
            # Mỗi lần kiểm tra đối chứng bắt đầu từ cùng trạng thái ban đầu.
            initial_ok = Token(mode, token.key).verify(sample, t) == "ok"
            accepted_again = Token(mode, token.key).verify(sample, t) == "ok"
            before += initial_ok and accepted_again
            first += token.verify(sample, t) == "ok"
            after += token.verify(sample, t) == "ok"
        replay.append([mode.upper(), n, first, before, after])
    return {"time": datetime.fromtimestamp(now, timezone.utc).isoformat(),
            "start": start, "drift": rows, "reuse": replay}
