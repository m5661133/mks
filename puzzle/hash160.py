"""
دوال التجزئة والعنونة: HASH160 و Base58Check وعنوان P2PKH.

المسار الكامل:
    المفتاح العام (بايتات) → SHA-256 → RIPEMD-160 → HASH160 (20 بايت)
    HASH160 → Base58Check → عنوان بيتكوين (يبدأ بـ 1)

ملاحظة مهمة: HASH160 دالة اتجاه واحد. لا يمكن عكسها. لذلك ألغاز #71 وأمثالها
التي لا تكشف إلا العنوان تتطلب بحثاً خطياً (تجربة مفاتيح) لا حلاً عكسياً.
"""

from __future__ import annotations

import hashlib


def _ripemd160(data: bytes) -> bytes:
    """
    RIPEMD-160 مع بديل خالص بلغة بايثون في حال عطّلت OpenSSL 3 هذه الدالة.
    """
    try:
        h = hashlib.new("ripemd160")
        h.update(data)
        return h.digest()
    except (ValueError, TypeError):
        return _ripemd160_pure(data)


def sha256(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def double_sha256(data: bytes) -> bytes:
    return sha256(sha256(data))


def hash160(data: bytes) -> bytes:
    """HASH160 = RIPEMD160(SHA256(data)) — 20 بايت."""
    return _ripemd160(sha256(data))


_B58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58encode(data: bytes) -> str:
    """ترميز Base58 خام (بدون Checksum)."""
    n = int.from_bytes(data, "big")
    chars = []
    while n > 0:
        n, rem = divmod(n, 58)
        chars.append(_B58_ALPHABET[rem])
    # كل بايت 0x00 في المقدمة يصبح '1'
    pad = len(data) - len(data.lstrip(b"\x00"))
    return "1" * pad + "".join(reversed(chars))


def b58decode(s: str) -> bytes:
    n = 0
    for ch in s:
        n = n * 58 + _B58_ALPHABET.index(ch)
    # عدد البايتات: أعد بناء الطول من الأصفار البادئة
    body = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    pad = len(s) - len(s.lstrip("1"))
    return b"\x00" * pad + body


def base58check_encode(payload: bytes, version: int = 0x00) -> str:
    """
    Base58Check: version || payload || checksum(4)
    version = 0x00 لعناوين P2PKH في الشبكة الرئيسية (تبدأ بـ 1).
    """
    data = bytes([version]) + payload
    checksum = double_sha256(data)[:4]
    return b58encode(data + checksum)


def base58check_decode(s: str) -> tuple[int, bytes]:
    """يفكّ ويتحقق من الـ checksum. يعيد (version, payload)."""
    raw = b58decode(s)
    if len(raw) < 5:
        raise ValueError("سلسلة Base58Check قصيرة جداً")
    data, checksum = raw[:-4], raw[-4:]
    if double_sha256(data)[:4] != checksum:
        raise ValueError("checksum غير صحيح — العنوان تالف")
    return data[0], data[1:]


def hash160_to_address(h160: bytes, version: int = 0x00) -> str:
    """HASH160 (20 بايت) → عنوان P2PKH."""
    if len(h160) != 20:
        raise ValueError("HASH160 يجب أن يكون 20 بايت")
    return base58check_encode(h160, version)


def address_to_hash160(address: str) -> bytes:
    """عنوان P2PKH → HASH160 (20 بايت). مفيد لتحويل هدف اللغز إلى قيمة للمقارنة."""
    version, payload = base58check_decode(address)
    if len(payload) != 20:
        raise ValueError("ليس عنوان P2PKH صالحاً")
    return payload


# ---------------------------------------------------------------------------
# تنفيذ RIPEMD-160 خالص (بديل احتياطي فقط). المرجع: مواصفة RIPEMD-160.
# ---------------------------------------------------------------------------
def _ripemd160_pure(message: bytes) -> bytes:
    import struct

    def rol(x, n):
        return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF

    def f(j, x, y, z):
        if j < 16:
            return x ^ y ^ z
        if j < 32:
            return (x & y) | (~x & z)
        if j < 48:
            return (x | ~y) ^ z
        if j < 64:
            return (x & z) | (y & ~z)
        return x ^ (y | ~z)

    K = [0x00000000, 0x5A827999, 0x6ED9EBA1, 0x8F1BBCDC, 0xA953FD4E]
    KP = [0x50A28BE6, 0x5C4DD124, 0x6D703EF3, 0x7A6D76E9, 0x00000000]
    R = [
        0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15,
        7, 4, 13, 1, 10, 6, 15, 3, 12, 0, 9, 5, 2, 14, 11, 8,
        3, 10, 14, 4, 9, 15, 8, 1, 2, 7, 0, 6, 13, 11, 5, 12,
        1, 9, 11, 10, 0, 8, 12, 4, 13, 3, 7, 15, 14, 5, 6, 2,
        4, 0, 5, 9, 7, 12, 2, 10, 14, 1, 3, 8, 11, 6, 15, 13,
    ]
    RP = [
        5, 14, 7, 0, 9, 2, 11, 4, 13, 6, 15, 8, 1, 10, 3, 12,
        6, 11, 3, 7, 0, 13, 5, 10, 14, 15, 8, 12, 4, 9, 1, 2,
        15, 5, 1, 3, 7, 14, 6, 9, 11, 8, 12, 2, 10, 0, 4, 13,
        8, 6, 4, 1, 3, 11, 15, 0, 5, 12, 2, 13, 9, 7, 10, 14,
        12, 15, 10, 4, 1, 5, 8, 7, 6, 2, 13, 14, 0, 3, 9, 11,
    ]
    S = [
        11, 14, 15, 12, 5, 8, 7, 9, 11, 13, 14, 15, 6, 7, 9, 8,
        7, 6, 8, 13, 11, 9, 7, 15, 7, 12, 15, 9, 11, 7, 13, 12,
        11, 13, 6, 7, 14, 9, 13, 15, 14, 8, 13, 6, 5, 12, 7, 5,
        11, 12, 14, 15, 14, 15, 9, 8, 9, 14, 5, 6, 8, 6, 5, 12,
        9, 15, 5, 11, 6, 8, 13, 12, 5, 12, 13, 14, 11, 8, 5, 6,
    ]
    SP = [
        8, 9, 9, 11, 13, 15, 15, 5, 7, 7, 8, 11, 14, 14, 12, 6,
        9, 13, 15, 7, 12, 8, 9, 11, 7, 7, 12, 7, 6, 15, 13, 11,
        9, 7, 15, 11, 8, 6, 6, 14, 12, 13, 5, 14, 13, 13, 7, 5,
        15, 5, 8, 11, 14, 14, 6, 14, 6, 9, 12, 9, 12, 5, 15, 8,
        8, 5, 12, 9, 12, 5, 14, 6, 8, 13, 6, 5, 15, 13, 11, 11,
    ]

    h0, h1, h2, h3, h4 = (
        0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476, 0xC3D2E1F0,
    )

    ml = len(message) * 8
    message += b"\x80"
    while len(message) % 64 != 56:
        message += b"\x00"
    message += struct.pack("<Q", ml & 0xFFFFFFFFFFFFFFFF)

    for off in range(0, len(message), 64):
        X = list(struct.unpack("<16I", message[off:off + 64]))
        al, bl, cl, dl, el = h0, h1, h2, h3, h4
        ar, br, cr, dr, er = h0, h1, h2, h3, h4
        for j in range(80):
            t = (al + f(j, bl, cl, dl) + X[R[j]] + K[j // 16]) & 0xFFFFFFFF
            t = (rol(t, S[j]) + el) & 0xFFFFFFFF
            al, bl, cl, dl, el = el, t, bl, rol(cl, 10), dl
            t = (ar + f(79 - j, br, cr, dr) + X[RP[j]] + KP[j // 16]) & 0xFFFFFFFF
            t = (rol(t, SP[j]) + er) & 0xFFFFFFFF
            ar, br, cr, dr, er = er, t, br, rol(cr, 10), dr
        t = (h1 + cl + dr) & 0xFFFFFFFF
        h1 = (h2 + dl + er) & 0xFFFFFFFF
        h2 = (h3 + el + ar) & 0xFFFFFFFF
        h3 = (h4 + al + br) & 0xFFFFFFFF
        h4 = (h0 + bl + cr) & 0xFFFFFFFF
        h0 = t

    return struct.pack("<5I", h0, h1, h2, h3, h4)
