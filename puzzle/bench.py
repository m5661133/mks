"""
قياس معدّل المجموعة التعليمية فعلياً (CPU، بايثون خالص).

الغرض: أن تلمس بنفسك حجم الفارق. هذا التنفيذ بطيء جداً (آلاف المفاتيح/ثانية)،
بينما GPU حقيقي يعطي مئات الملايين. القيمة هنا تعليمية: تفهم لماذا القوة
الغاشمة على الألغاز الكبيرة تحتاج GPU وبرامج مخصّصة، لا سكربت بايثون.

⚠️ لا تستخدم هذا الرقم لتقدير جدوى GPU. لقياس GPU الحقيقي شغّل BitCrack/Kangaroo
على جهازك، خذ معدّله (keys/s)، ثم مرّره لـ estimate.analyze.
"""

from __future__ import annotations

import time

from . import secp256k1 as ec
from .hash160 import hash160


def benchmark_derive(iterations: int = 2000, start: int = 0x400000000000000000) -> dict:
    """
    يقيس معدّل السلسلة الكاملة (P += G → ترميز → hash160) بأسلوب البحث الخطي.
    يعيد dict فيه المعدّل keys/s.
    """
    point = ec.scalar_mult(start, ec.G)
    t0 = time.perf_counter()
    for _ in range(iterations):
        pub = ec.encode_public_key(point, compressed=True)
        hash160(pub)
        point = ec.point_add(point, ec.G)
    elapsed = time.perf_counter() - t0
    rate = iterations / elapsed if elapsed > 0 else 0.0
    return {
        "iterations": iterations,
        "seconds": round(elapsed, 4),
        "keys_per_second": round(rate, 1),
        "note": "CPU بايثون خالص — تعليمي فقط، ليس مرجعاً لأداء GPU",
    }
