"""
عرض حيّ لطريقة الحل — «شاهد كيف يُحل اللغز على الجهاز» قبل تشغيل الكروت.

هذا هو جوهر المرحلة الأولى: تفهم المنطق على CPU بنطاقات صغيرة، ثم تشغّل نفس
المنطق على GPU بنطاقات كبيرة. أدوات GPU (BitCrack / VanitySearch / Kangaroo)
تفعل بالضبط ما تراه هنا، لكن بمليارات المفاتيح في الثانية.

يتألف العرض من ثلاث مراحل:
  1) إعادة حلّ لغز بيتكوين حقيقي محلول (#5) من عنوانه فقط  → إثبات صحة المنطق.
  2) لغز تدريبي أكبر بالبحث الخطي  → إحساس بالتوسّع والزمن.
  3) نفس اللغز بكنغرين حين يكون المفتاح العام معروفاً  → الفرق O(N) مقابل O(√N).
"""

from __future__ import annotations

import time

from . import secp256k1 as ec
from .hash160 import address_to_hash160
from .kangaroo import solve as kangaroo_solve
from .keys import derive
from .linear_search import linear_search
from .puzzles import KNOWN_SOLVED, puzzle_range
from .verify import verify_key_for_address


def _line(title: str) -> None:
    print("\n" + "─" * 64)
    print(f"  {title}")
    print("─" * 64)


def stage1_real_puzzle(number: int = 5) -> None:
    """أعد حلّ لغز حقيقي محلول من عنوانه فقط — لإثبات أن المنطق صحيح."""
    kp = KNOWN_SOLVED[number]
    lo, hi = puzzle_range(number)
    _line(f"المرحلة 1: إعادة حلّ لغز بيتكوين حقيقي #{number} من العنوان فقط")
    print(f"  العنوان الهدف (هذا كل ما نعرفه): {kp.address_compressed}")
    print(f"  النطاق المعلن للغز #{number}: [{lo:#x} .. {hi:#x}]  ({hi - lo + 1} مفتاح)")
    print(f"  HASH160 الهدف = {address_to_hash160(kp.address_compressed).hex()}")
    print("\n  نجرّب كل مفتاح في النطاق: k → المفتاح العام → HASH160 → قارن ...")

    t0 = time.perf_counter()
    res = linear_search(lo, hi, [kp.address_compressed])
    dt = time.perf_counter() - t0

    assert res.found, "لم يُعثر — خطأ في المنطق"
    print(f"\n  ✓ وُجد المفتاح الخاص: {res.private_key:#x}  ({res.private_key})")
    print(f"    بعد فحص {res.checked} مفتاح في {dt:.4f} ثانية")

    # تحقّق مستقل (شرط النجاح في الخطة)
    ok = verify_key_for_address(res.private_key, kp.address_compressed)
    matches_known = res.private_key == kp.private_key
    print(f"  ✓ تحقّق مستقل: المفتاح ينتج العنوان الهدف = {ok}")
    print(f"  ✓ يطابق المفتاح المعلن للغز #{number} = {matches_known}")
    print("\n  الخلاصة: نفس هذا المنطق بالضبط يُشغَّل على GPU — لكن على نطاق ضخم.")


def stage2_linear_training(bits: int = 20) -> None:
    """لغز تدريبي أكبر بالبحث الخطي — لتلمس التوسّع والزمن."""
    lo, hi = puzzle_range(bits)
    # سرّ داخل النطاق (نصنعه لنعرف الجواب، لكن البحث لا يستخدمه)
    secret = lo + (hi - lo) * 2 // 3
    address = derive(secret).address_compressed
    _line(f"المرحلة 2: لغز تدريبي {bits}-bit بالبحث الخطي (المسار الأول)")
    print(f"  النطاق: [{lo:#x} .. {hi:#x}]  ({hi - lo + 1} مفتاح محتمل)")
    print(f"  العنوان الهدف: {address}")
    print("  نبحث خطياً من بداية النطاق ...")

    t0 = time.perf_counter()
    res = linear_search(lo, hi, [address])
    dt = time.perf_counter() - t0

    rate = res.checked / dt if dt > 0 else 0
    print(f"\n  ✓ وُجد: {res.private_key:#x} بعد فحص {res.checked} مفتاح")
    print(f"    الزمن: {dt:.3f} ث  |  المعدّل: ~{rate:,.0f} مفتاح/ثانية (CPU بايثون)")
    print(f"  ملاحظة: لو كان النطاق ضعف الحجم (لغز {bits + 1}) لتضاعف الزمن. هذا")
    print("  سبب استحالة القوة الغاشمة على الألغاز الكبيرة دون GPU.")


def stage3_kangaroo(bits: int = 32) -> None:
    """نفس اللغز لكن بمفتاح عام معروف: كنغرين يحلّ بـ~√N بدل N."""
    lo, hi = puzzle_range(bits)
    secret = lo + (hi - lo) // 2 + 12345
    pub_point = ec.public_key_point(secret)
    width = hi - lo
    _line(f"المرحلة 3: لغز {bits}-bit بكنغرين بولارد (المسار الثاني — مفتاح عام معروف)")
    print(f"  النطاق: [{lo:#x} .. {hi:#x}]  (عرض = {width:,} = 2^{bits - 1})")
    print(f"  المفتاح العام المعطى: {ec.encode_public_key(pub_point).hex()}")
    print(f"  بحث خطي كان سيحتاج ~{width:,} خطوة.")
    print(f"  كنغرين يتوقّع ~√العرض ≈ {int(width ** 0.5):,} خطوة فقط ...")

    t0 = time.perf_counter()
    res = kangaroo_solve(pub_point, lo, hi)
    dt = time.perf_counter() - t0

    assert res.found, "فشل كنغرين"
    speedup = width / res.steps if res.steps else float("inf")
    print(f"\n  ✓ حُلّ ECDLP: k = {res.private_key:#x}")
    print(f"    في {res.steps:,} خطوة فقط ({dt:.3f} ث) — تسريع ~{speedup:,.0f}× مقابل الخطي")
    print("  هذا سبب أهمية الألغاز التي كُشف مفتاحها العام: الجذر التربيعي يغيّر كل شيء.")


def walk_puzzle(number: int) -> None:
    """
    درس مفصّل: حلّ لغز محلول صغير (1..5) وكشف كل قيمة وسيطة في السلسلة.
    مثالي للتعلّم بالتسلّق: ابدأ #1 ثم #2 ثم #3 ...
    """
    from .hash160 import _ripemd160, hash160_to_address, sha256
    from .keys import derive
    from .puzzles import KNOWN_KEYS

    if number not in KNOWN_KEYS:
        raise ValueError("هذا الدرس للألغاز الصغيرة المحلولة فقط (1..20)")

    announced_key = KNOWN_KEYS[number]
    lo, hi = puzzle_range(number)
    # العنوان الهدف هو العنوان الحقيقي للّغز (نشتقّه من مفتاحه المعلن)
    target = derive(announced_key).address_compressed

    print("=" * 66)
    print(f"  حلّ اللغز #{number} — خطوة بخطوة")
    print("=" * 66)
    print(f"\n[معطى اللغز]  كل ما نعرفه هو العنوان الهدف:")
    print(f"    {target}")
    print(f"    النطاق: [2^{number - 1} .. 2^{number}-1] = [{lo} .. {hi}]"
          f"  ⇒  {hi - lo + 1} مفتاح محتمل")
    print(f"    HASH160 الهدف: {address_to_hash160(target).hex()}")

    print(f"\n[البحث]  نجرّب مفاتيح النطاق واحداً واحداً حتى نطابق الهدف ...")
    res = linear_search(lo, hi, [target])
    assert res.found
    k = res.private_key
    print(f"    ✓ المفتاح المطابق: k = {k} ({k:#x}) بعد فحص {res.checked} مفتاح")

    print(f"\n[السلسلة الكاملة للمفتاح {k}]")
    P = ec.scalar_mult(k, ec.G)
    print(f"  1) P = k·G   P.x = {P[0]:#066x}")
    print(f"               P.y = {P[1]:#066x}")
    pub = ec.encode_public_key(P, compressed=True)
    print(f"  2) المفتاح العام المضغوط = {pub.hex()}")
    s = sha256(pub)
    print(f"  3) SHA-256               = {s.hex()}")
    h = _ripemd160(s)
    print(f"  4) RIPEMD-160 (HASH160)  = {h.hex()}")
    addr = hash160_to_address(h)
    print(f"  5) Base58Check ⇒ العنوان = {addr}")

    print(f"\n[التحقّق]  الناتج == الهدف ؟ {addr == target}")
    print(f"\n✅ حُلّ اللغز #{number}. المفتاح الخاص = {k} ({k:#x})")
    print(f"    يطابق المفتاح المعلن في الجداول العامة ؟ {k == announced_key}")
    if number < 20:
        print(f"   التالي: python -m puzzle.cli lesson {number + 1}")
    else:
        print("   بعد #20 يصبح النطاق كبيراً جداً على CPU — هنا يبدأ دور GPU.")


def practice(
    bits: int = 25,
    *,
    progress_every: int = 20000,
    offset: int | None = None,
    out_file: str = "found_keys.txt",
) -> None:
    """
    تمرين «محسوس» بحجم لغز معيّن: تشاهد المحاولات تمرّ حيّة، ثم يُحفظ المفتاح.

    ملاحظة: هذا لغز تدريبي بنفس *حجم* اللغز الحقيقي (نصنع سرّاً داخل النطاق
    ونعيد إيجاده)، لتفهم الآلية دون انتظار مسح كامل. اللغز الحقيقي #{bits}
    يتطلب عنوانه الحقيقي ومسحاً قد يطول.
    """
    import os
    import time

    from .keys import derive
    from .verify import verify_key_for_address

    lo, hi = puzzle_range(bits)
    width = hi - lo + 1
    if offset is None:
        offset = min(width - 1, 300000)  # يجد بعد ثوانٍ قليلة للعرض
    secret = lo + offset
    address = derive(secret).address_compressed

    print("=" * 66)
    print(f"  تمرين محسوس بحجم لغز {bits}-bit — شاهد المحاولات حيّة")
    print("=" * 66)
    print(f"  النطاق: [{lo:#x} .. {hi:#x}]  ({width:,} مفتاح محتمل)")
    print(f"  العنوان الهدف: {address}")
    print(f"  نبدأ التجربة من أول النطاق ... (نطبع كل {progress_every:,} محاولة)\n")

    def cb(k, checked):
        a = derive(k).address_compressed
        print(f"  ⏳ {checked:>10,} محاولة | آخر مفتاح: {k:#x} → {a}  (لا يطابق)")

    t0 = time.perf_counter()
    res = linear_search(lo, hi, [address], progress_every=progress_every, on_progress=cb)
    dt = time.perf_counter() - t0
    assert res.found

    print(f"\n  🎯 تطابق! المفتاح الخاص = {res.private_key}  ({res.private_key:#x})")
    print(f"     بعد {res.checked:,} محاولة في {dt:.1f} ثانية"
          f"  (~{res.checked / dt:,.0f} محاولة/ث)")

    ok = verify_key_for_address(res.private_key, address)
    print(f"  ✅ تحقّق مستقل: المفتاح ينتج العنوان الهدف = {ok}")

    # حفظ المفتاح في ملف — هنا «يُخزَّن الرقم»
    path = os.path.abspath(out_file)
    with open(out_file, "a", encoding="utf-8") as f:
        f.write(
            f"تمرين {bits}-bit | key_dec={res.private_key} | "
            f"key_hex={res.private_key:#x} | address={address} | verified={ok}\n"
        )
    print(f"\n  💾 خُزّن المفتاح في الملف:\n     {path}")
    print("     (افتحه من Finder أو بالأمر:  cat found_keys.txt )")


def compare_search(bits: int = 16, *, offset: int | None = None, seed: int = 1) -> None:
    """قارن المتسلسل مقابل العشوائي على نفس اللغز: الوقت وعدد المحاولات."""
    import time

    from .keys import derive
    from .linear_search import linear_search, random_search

    lo, hi = puzzle_range(bits)
    width = hi - lo + 1
    if offset is None:
        offset = width // 2
    secret = lo + offset
    target = derive(secret).address_compressed

    print("=" * 66)
    print(f"  مقارنة: متسلسل ضد عشوائي — لغز {bits}-bit ({width:,} احتمال)")
    print(f"  السرّ عند موضع {offset:,} من النطاق")
    print("=" * 66)

    # متسلسل (من البداية)
    t0 = time.perf_counter()
    r1 = linear_search(lo, hi, [target])
    dt1 = time.perf_counter() - t0
    rate1 = r1.checked / dt1 if dt1 else 0

    # عشوائي (سقف محاولات سخيّ = 5 أضعاف النطاق)
    t0 = time.perf_counter()
    r2 = random_search(lo, hi, [target], max_attempts=width * 5, seed=seed)
    dt2 = time.perf_counter() - t0
    rate2 = r2.checked / dt2 if dt2 else 0

    print(f"\n  {'الطريقة':<12}{'وجده؟':<8}{'المحاولات':>14}{'الوقت(ث)':>12}{'محاولة/ث':>14}")
    print("  " + "-" * 58)
    print(f"  {'متسلسل':<14}{'نعم' if r1.found else 'لا':<10}"
          f"{r1.checked:>12,}{dt1:>12.2f}{rate1:>14,.0f}")
    print(f"  {'عشوائي':<14}{'نعم' if r2.found else 'لا':<10}"
          f"{r2.checked:>12,}{dt2:>12.2f}{rate2:>14,.0f}")

    print("\n  الخلاصة:")
    print(f"   • سرعة المتسلسل لكل مفتاح أعلى (~{rate1 / rate2:.1f}× أسرع) بفضل P += G.")
    print("   • عدد محاولات العشوائي عادةً أكبر (تكرار + لا ترتيب).")
    print("   • احتمال الإصابة نفسه نظرياً، لكن المتسلسل أكفأ عملياً ولا يكرّر.")


def create_puzzle(bits: int = 24, *, seed: int | None = None,
                  out: str = "my_puzzle.txt") -> None:
    """
    اصنع «مسابقتك» الخاصة: مفتاح سرّي داخل مدى صغير، وانشر العنوان فقط.
    تلعب هنا دور *صانع* اللغز (مثل مؤلف تحدّي بيتكوين).
    """
    import os
    import random as _random

    from .keys import derive, private_key_to_wif
    from .puzzles import puzzle_range

    rng = _random.Random(seed)
    lo, hi = puzzle_range(bits)
    secret = rng.randint(lo, hi)  # الرقم السرّي داخل المدى الصغير
    idt = derive(secret)

    print("=" * 66)
    print(f"  🧩 صنعتَ مسابقة بحجم {bits}-bit")
    print("=" * 66)
    print("\n  ✅ الجزء المنشور (تعطيه للحلّال — العنوان والمدى فقط):")
    print(f"     العنوان الهدف: {idt.address_compressed}")
    print(f"     المدى: [{lo:#x} .. {hi:#x}]  ({hi - lo + 1:,} احتمال)")
    print("\n  🔒 الجزء السرّي (تخفيه — هذا هو «الجواب»):")
    print(f"     المفتاح الخاص = {secret}  ({secret:#x})")
    print(f"     WIF = {private_key_to_wif(secret)}")

    # ملف المسابقة يحوي المنشور فقط (لا الجواب) — كأنك نشرته
    with open(out, "w", encoding="utf-8") as f:
        f.write(f"address={idt.address_compressed}\nbits={bits}\n"
                f"range_start={lo:#x}\nrange_end={hi:#x}\n")
    print(f"\n  💾 حُفظ الجزء المنشور في: {os.path.abspath(out)}")
    print(f"\n  الآن حُلّها كأنك لا تعرف الجواب:")
    print(f"     python -m puzzle.cli solve --address {idt.address_compressed} --bits {bits}")


def solve_challenge(address: str, bits: int, *, progress_every: int = 50000) -> None:
    """
    حُلّ مسابقة: ابحث في مدى اللغز عن المفتاح الذي ينتج العنوان.
    تلعب هنا دور *الحلّال* (مثل صائد الجائزة).
    """
    import time

    from .keys import derive, private_key_to_wif
    from .puzzles import puzzle_range

    lo, hi = puzzle_range(bits)
    print("=" * 66)
    print(f"  🔍 حلّ مسابقة {bits}-bit")
    print("=" * 66)
    print(f"  العنوان الهدف: {address}")
    print(f"  المدى: [{lo:#x} .. {hi:#x}]  ({hi - lo + 1:,} احتمال)\n")

    def cb(k, checked):
        print(f"  ⏳ {checked:>10,} محاولة | عند {k:#x}  (لم يطابق بعد)")

    t0 = time.perf_counter()
    res = linear_search(lo, hi, [address], progress_every=progress_every, on_progress=cb)
    dt = time.perf_counter() - t0

    if not res.found:
        print("\n  ❌ لم يُعثر على المفتاح في هذا المدى (تأكّد من العنوان والحجم).")
        return
    k = res.private_key
    print(f"\n  🎯 وُجد المفتاح! = {k}  ({k:#x})")
    print(f"     WIF = {private_key_to_wif(k)}")
    print(f"     بعد {res.checked:,} محاولة في {dt:.1f} ث")
    print(f"  ✅ تحقّق: العنوان الناتج = {derive(k).address_compressed}")
    print(f"           يساوي الهدف ؟ {derive(k).address_compressed == address}")


def run_all(*, real: int = 5, linear_bits: int = 20, kangaroo_bits: int = 32) -> None:
    print("=" * 64)
    print("  عرض حيّ: كيف يُحلّ لغز بيتكوين على الجهاز")
    print("=" * 64)
    stage1_real_puzzle(real)
    stage2_linear_training(linear_bits)
    stage3_kangaroo(kangaroo_bits)
    _line("انتهى العرض")
    print("  فهمت الآن المنطق. الخطوة التالية: تشغيل نفس المنطق على الكرتين (GPU)")
    print("  محلياً بأدوات BitCrack/Kangaroo. راجع docs/كيف-يُحل-اللغز-خطوة-بخطوة.md")
