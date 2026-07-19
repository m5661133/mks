"""
secp256k1 — منحنى بيتكوين الإهليلجي، تنفيذ تعليمي خالص بلا أي مكتبات خارجية.

الغرض تعليمي: فهم العملية P = k·G وكيف يُشتق المفتاح العام من المفتاح الخاص.
هذا التنفيذ صحيح لكنه بطيء عمداً من أجل الوضوح؛ لا يُستخدم في الإنتاج أو
لأي عملية توقيع حقيقية. للتوقيع الحقيقي استعمل مكتبة مدققة مثل libsecp256k1.

The curve equation:  y^2 = x^3 + 7  (mod p)
"""

from __future__ import annotations

from typing import Optional, Tuple

# معاملات المنحنى القياسية secp256k1
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
A = 0
B = 7
GX = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
GY = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
# ترتيب المجموعة (عدد النقاط) — كل مفتاح خاص صالح في المجال [1, N-1]
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

# نقطة اللانهاية (العنصر المحايد) تُمثَّل بـ None
Point = Optional[Tuple[int, int]]

G: Point = (GX, GY)


def inverse_mod(k: int, m: int = P) -> int:
    """المعكوس الضربي لـ k في حقل الأعداد mod m، عبر خوارزمية إقليدس الممتدة."""
    if k == 0:
        raise ZeroDivisionError("لا يوجد معكوس للصفر")
    return pow(k % m, -1, m)


def is_on_curve(point: Point) -> bool:
    """التحقق من أن النقطة تقع فعلاً على المنحنى."""
    if point is None:
        return True
    x, y = point
    return (y * y - (x * x * x + A * x + B)) % P == 0


def point_add(p1: Point, p2: Point) -> Point:
    """جمع نقطتين على المنحنى (قانون الجمع الإهليلجي)."""
    if p1 is None:
        return p2
    if p2 is None:
        return p1

    x1, y1 = p1
    x2, y2 = p2

    if x1 == x2 and (y1 + y2) % P == 0:
        # p1 == -p2  → النتيجة نقطة اللانهاية
        return None

    if p1 == p2:
        # المماس (تضعيف النقطة)
        s = (3 * x1 * x1 + A) * inverse_mod(2 * y1, P) % P
    else:
        s = (y2 - y1) * inverse_mod(x2 - x1, P) % P

    x3 = (s * s - x1 - x2) % P
    y3 = (s * (x1 - x3) - y1) % P
    return (x3, y3)


def point_double(p: Point) -> Point:
    return point_add(p, p)


def point_negate(p: Point) -> Point:
    if p is None:
        return None
    x, y = p
    return (x, (-y) % P)


def scalar_mult(k: int, point: Point = G) -> Point:
    """
    الضرب العددي k·point عبر خوارزمية «التضعيف والجمع».
    هذه هي العملية الأساسية:  المفتاح العام = k · G  حيث k المفتاح الخاص.
    """
    if point is None or k % N == 0:
        return None
    if k < 0:
        return scalar_mult(-k, point_negate(point))

    result: Point = None
    addend: Point = point
    while k:
        if k & 1:
            result = point_add(result, addend)
        addend = point_double(addend)
        k >>= 1
    return result


def public_key_point(private_key: int) -> Point:
    """المفتاح العام كنقطة (x, y) من مفتاح خاص عددي."""
    if not (1 <= private_key < N):
        raise ValueError("المفتاح الخاص يجب أن يكون في المجال [1, N-1]")
    return scalar_mult(private_key, G)


def encode_public_key(point: Point, compressed: bool = True) -> bytes:
    """
    ترميز المفتاح العام إلى بايتات:
      - غير مضغوط: 0x04 || X(32) || Y(32)
      - مضغوط:     0x02/0x03 || X(32)   (البادئة حسب زوجية Y)
    """
    if point is None:
        raise ValueError("لا يمكن ترميز نقطة اللانهاية")
    x, y = point
    xb = x.to_bytes(32, "big")
    if compressed:
        prefix = b"\x02" if (y % 2 == 0) else b"\x03"
        return prefix + xb
    return b"\x04" + xb + y.to_bytes(32, "big")


def decode_public_key(data: bytes) -> Point:
    """فك ترميز مفتاح عام (مضغوط أو غير مضغوط) إلى نقطة (x, y)."""
    if len(data) == 65 and data[0] == 0x04:
        x = int.from_bytes(data[1:33], "big")
        y = int.from_bytes(data[33:65], "big")
        point = (x, y)
        if not is_on_curve(point):
            raise ValueError("النقطة غير المضغوطة ليست على المنحنى")
        return point
    if len(data) == 33 and data[0] in (0x02, 0x03):
        x = int.from_bytes(data[1:33], "big")
        # y^2 = x^3 + 7  → y = sqrt mod p
        alpha = (pow(x, 3, P) + B) % P
        # p ≡ 3 (mod 4) لذا الجذر التربيعي = alpha^((p+1)/4)
        y = pow(alpha, (P + 1) // 4, P)
        if (y * y - alpha) % P != 0:
            raise ValueError("لا يوجد جذر تربيعي — نقطة غير صالحة")
        if (y % 2) != (data[0] & 1):
            y = P - y
        return (x, y)
    raise ValueError("طول أو بادئة مفتاح عام غير معروفة")
