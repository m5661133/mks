"""
البحث الخطي عن HASH160 داخل نطاق معروف — المسار الأول (ألغاز العنوان فقط).

الفكرة: عندما لا نملك إلا العنوان (HASH160)، لا مفرّ من تجربة المفاتيح واحداً
تلو الآخر. التحسين الوحيد المتاح في CPU هنا هو تجنّب إعادة الضرب العددي الكامل
في كل خطوة: نحسب P = k_start·G مرة واحدة، ثم P += G في كل خطوة (جمع نقطة واحد).

هذا التنفيذ تعليمي (CPU، بايثون). في الواقع يُستخدم GPU وبرامج مثل
VanitySearch / BitCrack، لكن المنطق واحد: توليد مفتاح → HASH160 → مقارنة.

تحذير كمّي: مساحة اللغز n هي 2^(n-1) مفتاح. حتى بمعدل GPU مرتفع، الألغاز
الكبيرة (مثل #71) تبقى خارج المتناول عملياً. راجع docs للحساب الاحتمالي.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional

from . import secp256k1 as ec
from .hash160 import hash160


@dataclass
class SearchResult:
    found: bool
    private_key: Optional[int] = None
    checked: int = 0


def _targets_as_bytes(targets) -> set[bytes]:
    out: set[bytes] = set()
    for t in targets:
        if isinstance(t, str):
            # قد يكون عنواناً أو hex
            from .hash160 import address_to_hash160

            if len(t) == 40:
                out.add(bytes.fromhex(t))
            else:
                out.add(address_to_hash160(t))
        else:
            out.add(bytes(t))
    return out


def random_search(
    start: int,
    end: int,
    targets: Iterable,
    *,
    max_attempts: int,
    seed: int | None = None,
    compressed: bool = True,
) -> SearchResult:
    """
    بحث عشوائي: يسحب مفاتيح عشوائية من المجال حتى المطابقة أو نفاد المحاولات.

    مهم: العشوائي *لا يستطيع* استخدام حيلة P += G، فيحسب ضرباً عددياً كاملاً في
    كل محاولة → أبطأ لكل مفتاح من المتسلسل. وباحتمال التكرار (مع الإرجاع) يكون
    متوسط عدد المحاولات لإصابة مفتاح واحد ≈ حجم النطاق (أسوأ من نصفه للمتسلسل).
    """
    import random as _random

    rng = _random.Random(seed)
    target_set = _targets_as_bytes(targets)
    checked = 0
    for _ in range(max_attempts):
        k = rng.randint(start, end)
        pub = ec.encode_public_key(ec.scalar_mult(k, ec.G), compressed=compressed)
        checked += 1
        if hash160(pub) in target_set:
            return SearchResult(found=True, private_key=k, checked=checked)
    return SearchResult(found=False, checked=checked)


def linear_search(
    start: int,
    end: int,
    targets: Iterable,
    *,
    compressed: bool = True,
    progress_every: int = 0,
    on_progress=None,
) -> SearchResult:
    """
    ابحث في المجال المغلق [start, end] عن مفتاح خاص ينتج HASH160 ضمن targets.

    targets: عناوين، أو HASH160 بصيغة hex، أو بايتات.
    compressed: أي صيغة مفتاح عام تُجزّأ (الألغاز تستخدم المضغوط عادةً).

    نستخدم P += G تدريجياً بدل scalar_mult في كل خطوة → أسرع بكثير.
    """
    if start < 1 or end >= ec.N or start > end:
        raise ValueError("نطاق غير صالح")

    target_set = _targets_as_bytes(targets)
    point = ec.scalar_mult(start, ec.G)
    checked = 0
    k = start
    while k <= end:
        pub = ec.encode_public_key(point, compressed=compressed)
        if hash160(pub) in target_set:
            return SearchResult(found=True, private_key=k, checked=checked + 1)
        checked += 1
        if progress_every and on_progress and checked % progress_every == 0:
            on_progress(k, checked)
        point = ec.point_add(point, ec.G)
        k += 1
    return SearchResult(found=False, checked=checked)
