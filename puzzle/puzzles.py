"""
بنية تحدي «ألغاز بيتكوين» ودوال النطاق.

اللغز رقم n يخبّئ مفتاحاً خاصاً في المجال:
    [2^(n-1), 2^n - 1]
أي أن مساحة البحث = 2^(n-1) مفتاح، وتتضاعف مع كل رقم. هذه هي الحقيقة الكمّية
التي تحكم كل قرار: الجائزة تنمو خطياً بينما الصعوبة تتضاعف أسّياً.

نضع هنا عناوين معروفة لألغاز محلولة صغيرة للتحقق المستقل من الأدوات فقط
(المسار: أعد إنتاج حلول معلومة قبل مهاجمة المجهول).
"""

from __future__ import annotations

from dataclasses import dataclass


def puzzle_range(n: int) -> tuple[int, int]:
    """المجال [start, end] للغز رقم n (n ≥ 1)."""
    if n < 1:
        raise ValueError("رقم اللغز يجب أن يكون ≥ 1")
    return (1 << (n - 1), (1 << n) - 1)


def search_space(n: int) -> int:
    """عدد المفاتيح المحتملة في اللغز رقم n = 2^(n-1)."""
    return 1 << (n - 1)


def sqrt_space(n: int) -> int:
    """√(مساحة البحث) — تقدير حجم عمل كنغرين عند توفّر المفتاح العام."""
    import math

    return math.isqrt(search_space(n))


@dataclass(frozen=True)
class KnownPuzzle:
    number: int
    private_key: int
    address_compressed: str


# ألغاز محلولة صغيرة، مفاتيحها معلومة علناً — للتحقق من صحة الأدوات فقط.
# المفتاح هنا معروف مسبقاً؛ الهدف إثبات أن السلسلة (مفتاح→عنوان) تطابق الواقع.
KNOWN_SOLVED: dict[int, KnownPuzzle] = {
    1: KnownPuzzle(1, 0x1, "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH"),
    2: KnownPuzzle(2, 0x3, "1CUNEBjYrCn2y1SdiUMohaKUi4wpP326Lb"),
    3: KnownPuzzle(3, 0x7, "19ZewH8Kk1PDbSNdJ97FP4EiCjTRaZMZQA"),
    4: KnownPuzzle(4, 0x8, "1EhqbyUMvvs7BfL8goY6qcPbD6YKfPqb7e"),
    5: KnownPuzzle(5, 0x15, "1E6NuFjCi27W5zoXg8TRdcSRq84zJeBW3k"),
}

# المفاتيح المعلنة للألغاز المحلولة الصغيرة (1..20) — مطابقة للجداول العامة.
# النطاقات صغيرة بما يكفي لإعادة إيجادها بالبحث الخطي على CPU للتعلّم.
KNOWN_KEYS: dict[int, int] = {
    1: 0x1, 2: 0x3, 3: 0x7, 4: 0x8, 5: 0x15,
    6: 0x31, 7: 0x4C, 8: 0xE0, 9: 0x1D3, 10: 0x202,
    11: 0x483, 12: 0xA7B, 13: 0x1460, 14: 0x2930, 15: 0x68F3,
    16: 0xC936, 17: 0x1764F, 18: 0x3080D, 19: 0x5749F, 20: 0xD2C55,
}


def describe(n: int) -> dict:
    """ملخص وصفي للغز: النطاق، حجمه بالبت، مساحة البحث، وجذرها."""
    start, end = puzzle_range(n)
    return {
        "number": n,
        "range_start_hex": f"{start:x}",
        "range_end_hex": f"{end:x}",
        "bits": n,
        "search_space": search_space(n),
        "search_space_pow2": f"2^{n - 1}",
        "sqrt_space": sqrt_space(n),
    }
