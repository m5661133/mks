"""
Pollard Kangaroo — المسار الثاني (الألغاز التي كُشف مفتاحها العام).

عندما يكون المفتاح العام P معروفاً، والمفتاح الخاص k محصوراً في نطاق [a, b]،
يمكن حل لوغاريتم المنحنى المنفصل (ECDLP) بتعقيد ~O(√W) بدل O(W) للبحث الخطي،
حيث W = b - a. هذا هو الفرق الجوهري بين المسارين.

هذا تنفيذ تعليمي بخوارزمية «كنغرين»: أليف (tame) يبدأ من موضع معلوم، ووحشي
(wild) يبدأ من P المجهول. كلاهما يقفز بنفس الدالة العشوائية-الزائفة، ونسجّل
«النقاط المميّزة» (Distinguished Points). عند التقاء الكنغرين على نقطة واحدة
نستنتج k. يعمل عملياً على نطاقات صغيرة (≈ حتى 40 بت) لأنه بايثون خالص؛
البرامج الحقيقية (JeanLucPons/Kangaroo) تستخدم GPU لنطاقات أكبر بكثير.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from . import secp256k1 as ec


@dataclass
class KangarooResult:
    found: bool
    private_key: Optional[int] = None
    steps: int = 0


def _jump_table(width: int):
    """جدول قفزات بأطوال 2^i بحيث يقارب متوسط القفزة √W."""
    r = max(2, (width.bit_length() // 2) + 2)
    sizes = [1 << i for i in range(r)]
    points = [ec.scalar_mult(s, ec.G) for s in sizes]
    return sizes, points, r


def solve(
    public_key: ec.Point,
    a: int,
    b: int,
    *,
    max_steps: Optional[int] = None,
    dp_bits: Optional[int] = None,
) -> KangarooResult:
    """
    أوجد k في [a, b] بحيث public_key = k·G باستخدام كنغرين بولارد.

    public_key: نقطة (x, y) — استعمل ec.decode_public_key لفك الترميز أولاً.
    """
    if public_key is None:
        raise ValueError("المفتاح العام لا يمكن أن يكون نقطة اللانهاية")
    if a < 1 or b >= ec.N or a > b:
        raise ValueError("نطاق غير صالح")

    width = b - a
    if width == 0:
        return KangarooResult(found=True, private_key=a, steps=0)

    sizes, points, r = _jump_table(width)
    if dp_bits is None:
        dp_bits = max(1, (width.bit_length() // 2) - 2)
    dp_mask = (1 << dp_bits) - 1
    if max_steps is None:
        # سقف أمان سخيّ: مضاعفات من √W المتوقعة
        import math

        max_steps = 64 * int(math.isqrt(width) + 2) + 1000

    def jump_index(point: ec.Point) -> int:
        return point[0] & (r - 1) if (r & (r - 1)) == 0 else point[0] % r

    # الأليف يبدأ من منتصف النطاق (سلّم معلوم)
    tame_scalar = a + width // 2
    tame_point = ec.scalar_mult(tame_scalar, ec.G)
    tame_dist = 0

    # الوحشي يبدأ من المفتاح العام المجهول
    wild_point = public_key
    wild_dist = 0

    tame_dp: dict[tuple[int, int], int] = {}
    wild_dp: dict[tuple[int, int], int] = {}

    steps = 0
    while steps < max_steps:
        # خطوة الأليف
        idx = jump_index(tame_point)
        tame_dist += sizes[idx]
        tame_point = ec.point_add(tame_point, points[idx])
        if tame_point is not None and (tame_point[0] & dp_mask) == 0:
            if tame_point in wild_dp:
                # tame_scalar + tame_dist = k + wild_dist
                k = (tame_scalar + tame_dist) - wild_dp[tame_point]
                if a <= k <= b and ec.scalar_mult(k, ec.G) == public_key:
                    return KangarooResult(True, k, steps)
            tame_dp[tame_point] = tame_scalar + tame_dist

        # خطوة الوحشي
        idx = jump_index(wild_point)
        wild_dist += sizes[idx]
        wild_point = ec.point_add(wild_point, points[idx])
        if wild_point is not None and (wild_point[0] & dp_mask) == 0:
            if wild_point in tame_dp:
                # tame_total = k + wild_dist  →  k = tame_total - wild_dist
                k = tame_dp[wild_point] - wild_dist
                if a <= k <= b and ec.scalar_mult(k, ec.G) == public_key:
                    return KangarooResult(True, k, steps)
            wild_dp[wild_point] = wild_dist

        steps += 1

    return KangarooResult(found=False, steps=steps)
