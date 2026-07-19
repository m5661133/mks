"""
حاسبة الجدوى: من معدّل بحث فعلي (keys/s) إلى احتمال، عائد متوقّع، زمن، وتكلفة.

استعملها بعد قياس معدّلك الفعلي على العتاد (لا تعتمد رقماً منشوراً). تحوّل هذه
الوحدة أرقام الخطة (خطوة الأيام 15–30) إلى دوال قابلة للاختبار.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict

from .puzzles import search_space

SECONDS_PER_YEAR = 365 * 24 * 3600  # 31,536,000


# مرجع تقديري لكروت شائعة (بحث خطي، keys/s). قِس الحقيقي على جهازك!
# الأرقام تقريبية جداً وتعتمد على الأداة (BitCrack/VanitySearch) والضبط.
GPU_LINEAR_REFERENCE = {
    "GTX 1060": 0.15e9,
    "GTX 1080": 0.40e9,
    "GTX 1080 Ti": 0.60e9,
    "GTX 1080 + GTX 1060": 0.55e9,
    "RTX 5090 (مرجع الوثيقة)": 8.06e9,
}


@dataclass
class FeasibilityReport:
    puzzle: int
    keys_per_second: float
    search_space: int
    keys_per_year: float
    coverage_fraction_per_year: float  # نسبة النطاق المفحوصة في سنة
    probability_per_year: float
    expected_years_to_find: float  # الزمن المتوقّع للعثور (نصف المساحة)
    full_scan_years: float  # زمن فحص كامل المساحة
    ev_btc_per_year: float | None
    ev_usd_per_gpu_hour: float | None
    cost_per_1e15_keys_usd: float | None
    ev_over_cost: float | None  # قاعدة القرار: <0.25 تعليمي، >1 توسّع
    verdict: str | None

    def to_dict(self) -> dict:
        return asdict(self)


def analyze(
    puzzle: int,
    keys_per_second: float,
    *,
    prize_btc: float | None = None,
    btc_price_usd: float | None = None,
    gpu_price_usd_per_hour: float | None = None,
) -> FeasibilityReport:
    """
    حلّل جدوى مهاجمة لغز بالبحث الخطي عند معدّل معطى.

    prize_btc / btc_price_usd: لحساب العائد المتوقّع بالـBTC والدولار.
    gpu_price_usd_per_hour: لحساب تكلفة كل 10^15 مفتاح ومقارنة القيمة بالكلفة.
    """
    if keys_per_second <= 0:
        raise ValueError("المعدّل يجب أن يكون موجباً")

    space = search_space(puzzle)
    per_year = keys_per_second * SECONDS_PER_YEAR
    coverage = per_year / space
    prob_year = min(1.0, coverage)  # تبسيط: احتمال المرور على المفتاح في سنة
    full_scan_years = space / per_year
    expected_years = full_scan_years / 2  # المفتاح موزّع بانتظام ⇒ نصف المساحة متوسطاً

    ev_btc_year = None
    ev_usd_hour = None
    if prize_btc is not None:
        ev_btc_year = prize_btc * prob_year
        if btc_price_usd is not None:
            ev_usd_year = ev_btc_year * btc_price_usd
            ev_usd_hour = ev_usd_year / (SECONDS_PER_YEAR / 3600)

    cost_1e15 = None
    if gpu_price_usd_per_hour is not None:
        keys_per_hour = keys_per_second * 3600
        hours_per_1e15 = 1e15 / keys_per_hour
        cost_1e15 = hours_per_1e15 * gpu_price_usd_per_hour

    ev_cost = None
    verdict = None
    if ev_usd_hour is not None and gpu_price_usd_per_hour is not None:
        if gpu_price_usd_per_hour > 0:
            ev_cost = ev_usd_hour / gpu_price_usd_per_hour
        else:
            ev_cost = float("inf")  # حوسبة مجانية
        verdict = decide(ev_cost)

    return FeasibilityReport(
        puzzle=puzzle,
        keys_per_second=keys_per_second,
        search_space=space,
        keys_per_year=per_year,
        coverage_fraction_per_year=coverage,
        probability_per_year=prob_year,
        expected_years_to_find=expected_years,
        full_scan_years=full_scan_years,
        ev_btc_per_year=ev_btc_year,
        ev_usd_per_gpu_hour=ev_usd_hour,
        cost_per_1e15_keys_usd=cost_1e15,
        ev_over_cost=ev_cost,
        verdict=verdict,
    )


def decide(ev_over_cost: float) -> str:
    """قاعدة القرار من الوثيقة المرجعية."""
    if ev_over_cost < 0.25:
        return "تعليمي فقط — لا توسّع (EV/Cost < 0.25)"
    if ev_over_cost <= 1:
        return "لا توسّع، ابحث عن تحسين (0.25 ≤ EV/Cost ≤ 1)"
    return "توسّع تدريجي بعد تحقّق مستقل (EV/Cost > 1)"
