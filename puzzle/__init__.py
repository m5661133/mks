"""
مجموعة أدوات تعليمية لتحدي «ألغاز بيتكوين» — بلا تبعيات خارجية.

الوحدات:
    secp256k1     منحنى بيتكوين وعملية k·G
    hash160       SHA-256 / RIPEMD-160 / Base58Check / العنونة
    keys          الاشتقاق الكامل: مفتاح خاص → عنوان
    linear_search المسار الأول: بحث خطي عن HASH160 (ألغاز العنوان)
    kangaroo      المسار الثاني: كنغرين بولارد لحل ECDLP (ألغاز المفتاح العام)
    verify        التحقق المستقل من أي مفتاح مرشّح
    puzzles       بنية التحدي، النطاقات، وألغاز محلولة للتحقق

كل شيء تعليمي وبطيء عمداً من أجل الوضوح. راجع docs/استراتيجية-ألغاز-بيتكوين.md.
"""

from . import (  # noqa: F401
    bench,
    demo,
    estimate,
    hash160,
    kangaroo,
    keys,
    linear_search,
    puzzles,
    secp256k1,
    verify,
)

__all__ = [
    "secp256k1",
    "hash160",
    "keys",
    "linear_search",
    "kangaroo",
    "verify",
    "puzzles",
    "estimate",
    "bench",
]
