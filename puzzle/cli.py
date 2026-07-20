"""
واجهة سطر أوامر لمجموعة أدوات ألغاز بيتكوين.

أمثلة:
    python -m puzzle.cli derive 1
    python -m puzzle.cli derive 0x21 --wif
    python -m puzzle.cli info 71
    python -m puzzle.cli verify 3 --address 1CUNEBjYrCn2y1SdiUMohaKUi4wpP326Lb
    python -m puzzle.cli search --start 1 --end 100000 \
        --address 1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH
    python -m puzzle.cli kangaroo --a 1048576 --b 2097151 --pubkey 03...
    python -m puzzle.cli selftest
"""

from __future__ import annotations

import argparse
import json
import sys


def _parse_int(s: str) -> int:
    return int(s, 0)  # يدعم 0x... و العشري


def cmd_derive(args) -> int:
    from .keys import derive, private_key_to_wif

    k = _parse_int(args.key)
    idt = derive(k)
    out = idt.as_dict()
    if args.wif:
        out["wif_compressed"] = private_key_to_wif(k, compressed=True)
        out["wif_uncompressed"] = private_key_to_wif(k, compressed=False)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


def cmd_info(args) -> int:
    from .puzzles import KNOWN_SOLVED, describe

    d = describe(args.n)
    if args.n in KNOWN_SOLVED:
        kp = KNOWN_SOLVED[args.n]
        d["solved"] = True
        d["known_private_key_hex"] = f"{kp.private_key:x}"
        d["address_compressed"] = kp.address_compressed
    print(json.dumps(d, indent=2, ensure_ascii=False))
    return 0


def cmd_verify(args) -> int:
    from .verify import independent_report

    k = _parse_int(args.key)
    report = independent_report(k, args.address)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    ok = report.get("matches_target")
    if args.address is not None and not ok:
        return 1
    return 0


def cmd_search(args) -> int:
    from .linear_search import linear_search

    targets = []
    if args.address:
        targets.append(args.address)
    if args.hash160:
        targets.append(args.hash160)
    if not targets:
        print("حدد --address أو --hash160", file=sys.stderr)
        return 2

    def progress(k, checked):
        print(f"... فحص {checked} مفتاح، عند {k:x}", file=sys.stderr)

    res = linear_search(
        _parse_int(args.start),
        _parse_int(args.end),
        targets,
        compressed=not args.uncompressed,
        progress_every=args.progress_every,
        on_progress=progress if args.progress_every else None,
    )
    if res.found:
        print(json.dumps(
            {"found": True, "private_key_hex": f"{res.private_key:x}",
             "private_key_int": res.private_key, "checked": res.checked},
            indent=2, ensure_ascii=False))
        return 0
    print(json.dumps({"found": False, "checked": res.checked}, ensure_ascii=False))
    return 1


def cmd_kangaroo(args) -> int:
    from . import secp256k1 as ec
    from .kangaroo import solve

    pub = ec.decode_public_key(bytes.fromhex(args.pubkey))
    res = solve(pub, _parse_int(args.a), _parse_int(args.b),
                max_steps=args.max_steps)
    if res.found:
        print(json.dumps(
            {"found": True, "private_key_hex": f"{res.private_key:x}",
             "private_key_int": res.private_key, "steps": res.steps},
            indent=2, ensure_ascii=False))
        return 0
    print(json.dumps({"found": False, "steps": res.steps}, ensure_ascii=False))
    return 1


def cmd_estimate(args) -> int:
    from .estimate import GPU_LINEAR_REFERENCE, analyze

    rate = args.rate
    if rate is None and args.gpu:
        if args.gpu not in GPU_LINEAR_REFERENCE:
            print("كروت معروفة: " + ", ".join(GPU_LINEAR_REFERENCE), file=sys.stderr)
            return 2
        rate = GPU_LINEAR_REFERENCE[args.gpu]
    if rate is None:
        print("حدّد --rate (keys/s) أو --gpu", file=sys.stderr)
        return 2

    report = analyze(
        args.puzzle,
        rate,
        prize_btc=args.prize,
        btc_price_usd=args.btc_price,
        gpu_price_usd_per_hour=args.gpu_price,
    )
    print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    return 0


def cmd_bench(args) -> int:
    from .bench import benchmark_derive

    print(json.dumps(benchmark_derive(args.iterations), indent=2, ensure_ascii=False))
    return 0


def cmd_demo(args) -> int:
    from .demo import run_all, stage1_real_puzzle, stage2_linear_training, stage3_kangaroo

    if args.stage == 1:
        stage1_real_puzzle(args.real)
    elif args.stage == 2:
        stage2_linear_training(args.linear_bits)
    elif args.stage == 3:
        stage3_kangaroo(args.kangaroo_bits)
    else:
        run_all(real=args.real, linear_bits=args.linear_bits,
                kangaroo_bits=args.kangaroo_bits)
    return 0


def cmd_lesson(args) -> int:
    from .demo import walk_puzzle

    walk_puzzle(args.number)
    return 0


def cmd_practice(args) -> int:
    from .demo import practice

    practice(args.bits, progress_every=args.progress_every,
             offset=args.offset, out_file=args.out)
    return 0


def cmd_create(args) -> int:
    from .demo import create_puzzle

    create_puzzle(args.bits, seed=args.seed, out=args.out)
    return 0


def cmd_solve(args) -> int:
    from .demo import solve_challenge

    solve_challenge(args.address, args.bits, progress_every=args.progress_every)
    return 0


def cmd_compare(args) -> int:
    from .demo import compare_search

    compare_search(args.bits, offset=args.offset, seed=args.seed)
    return 0


def cmd_plan(args) -> int:
    from .rangemanager import plan_puzzle

    chunks = plan_puzzle(args.puzzle, args.workers)
    print(f"توزيع اللغز #{args.puzzle} على {args.workers} جهاز (بلا تداخل):\n")
    for c in chunks:
        print(f"  جهاز {c.index}:  [{c.start:#x} .. {c.end:#x}]  = {c.size:,} مفتاح")
    total = sum(c.size for c in chunks)
    print(f"\n  المجموع = {total:,} مفتاح  (يغطّي النطاق كاملاً، لا تكرار)")
    return 0


def cmd_selftest(args) -> int:
    from . import secp256k1 as ec
    from .kangaroo import solve
    from .keys import derive
    from .linear_search import linear_search
    from .puzzles import KNOWN_SOLVED, puzzle_range

    print("1) التحقق من ألغاز محلولة معروفة ...")
    for n, kp in KNOWN_SOLVED.items():
        idt = derive(kp.private_key)
        assert idt.address_compressed == kp.address_compressed, f"لغز {n} فشل"
        print(f"   ✓ لغز #{n}: {kp.address_compressed}")

    print("2) بحث خطي داخل نطاق لغز #20 ...")
    lo, hi = puzzle_range(20)
    # اختر مفتاحاً معلوماً داخل النطاق وأثبت أن البحث يجده
    secret = lo + 12345
    target = derive(secret).address_compressed
    res = linear_search(secret - 500, secret + 500, [target])
    assert res.found and res.private_key == secret, "فشل البحث الخطي"
    print(f"   ✓ وجد المفتاح {secret:x} بعد فحص {res.checked}")

    print("3) كنغرين بولارد على نطاق صغير (المفتاح العام معروف) ...")
    a, b = puzzle_range(24)
    secret = a + (b - a) // 3
    pub = ec.public_key_point(secret)
    res = solve(pub, a, b)
    assert res.found and res.private_key == secret, "فشل كنغرين"
    print(f"   ✓ حل ECDLP: k={secret:x} في {res.steps} خطوة")

    print("\nكل الاختبارات نجحت ✓")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="puzzle", description="أدوات ألغاز بيتكوين التعليمية")
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("derive", help="اشتق العنوان من مفتاح خاص")
    d.add_argument("key", help="المفتاح الخاص (عشري أو 0x...)")
    d.add_argument("--wif", action="store_true", help="أضف ترميز WIF")
    d.set_defaults(func=cmd_derive)

    i = sub.add_parser("info", help="معلومات لغز رقم n")
    i.add_argument("n", type=int)
    i.set_defaults(func=cmd_info)

    v = sub.add_parser("verify", help="تحقق مستقل من مفتاح")
    v.add_argument("key")
    v.add_argument("--address", default=None)
    v.set_defaults(func=cmd_verify)

    s = sub.add_parser("search", help="بحث خطي في نطاق")
    s.add_argument("--start", required=True)
    s.add_argument("--end", required=True)
    s.add_argument("--address", default=None)
    s.add_argument("--hash160", default=None)
    s.add_argument("--uncompressed", action="store_true")
    s.add_argument("--progress-every", type=int, default=0)
    s.set_defaults(func=cmd_search)

    k = sub.add_parser("kangaroo", help="حل ECDLP في نطاق (مفتاح عام معروف)")
    k.add_argument("--a", required=True)
    k.add_argument("--b", required=True)
    k.add_argument("--pubkey", required=True, help="مفتاح عام hex (مضغوط/غير مضغوط)")
    k.add_argument("--max-steps", type=int, default=None)
    k.set_defaults(func=cmd_kangaroo)

    e = sub.add_parser("estimate", help="حاسبة الجدوى: احتمال/عائد/زمن/تكلفة")
    e.add_argument("puzzle", type=int)
    e.add_argument("--rate", type=float, default=None, help="معدّل فعلي keys/s")
    e.add_argument("--gpu", default=None, help="اسم كرت مرجعي بدل --rate")
    e.add_argument("--prize", type=float, default=None, help="الجائزة بالـBTC")
    e.add_argument("--btc-price", type=float, default=None, help="سعر BTC بالدولار")
    e.add_argument("--gpu-price", type=float, default=None,
                   help="سعر ساعة GPU بالدولار (لحساب EV/Cost)")
    e.set_defaults(func=cmd_estimate)

    b = sub.add_parser("bench", help="قياس معدّل المجموعة على CPU (تعليمي)")
    b.add_argument("--iterations", type=int, default=2000)
    b.set_defaults(func=cmd_bench)

    dm = sub.add_parser("demo", help="عرض حيّ: كيف يُحلّ اللغز على الجهاز")
    dm.add_argument("--stage", type=int, default=0, choices=[0, 1, 2, 3],
                    help="0=الكل، 1=لغز حقيقي، 2=بحث خطي، 3=كنغرين")
    dm.add_argument("--real", type=int, default=5, help="رقم اللغز الحقيقي (1-5)")
    dm.add_argument("--linear-bits", type=int, default=20)
    dm.add_argument("--kangaroo-bits", type=int, default=32)
    dm.set_defaults(func=cmd_demo)

    ls = sub.add_parser("lesson", help="درس: حلّ لغز صغير خطوة بخطوة (1..20)")
    ls.add_argument("number", type=int, help="رقم اللغز (1 إلى 20)")
    ls.set_defaults(func=cmd_lesson)

    pr = sub.add_parser("practice", help="تمرين محسوس: شاهد المحاولات حيّة واحفظ المفتاح")
    pr.add_argument("--bits", type=int, default=25, help="حجم اللغز بالبت")
    pr.add_argument("--progress-every", type=int, default=20000,
                    help="اطبع سطراً كل كم محاولة")
    pr.add_argument("--offset", type=int, default=None,
                    help="موضع السرّ داخل النطاق (افتراضي ~300k = ثوانٍ)")
    pr.add_argument("--out", default="found_keys.txt", help="ملف حفظ المفتاح")
    pr.set_defaults(func=cmd_practice)

    cr = sub.add_parser("create", help="اصنع مسابقتك الخاصة (دور الصانع)")
    cr.add_argument("--bits", type=int, default=24, help="حجم اللغز بالبت")
    cr.add_argument("--seed", type=int, default=None, help="بذرة (اختياري)")
    cr.add_argument("--out", default="my_puzzle.txt", help="ملف حفظ المسابقة")
    cr.set_defaults(func=cmd_create)

    sv = sub.add_parser("solve", help="حُلّ مسابقة من عنوانها (دور الحلّال)")
    sv.add_argument("--address", required=True)
    sv.add_argument("--bits", type=int, required=True)
    sv.add_argument("--progress-every", type=int, default=50000)
    sv.set_defaults(func=cmd_solve)

    cmp = sub.add_parser("compare", help="قارن البحث المتسلسل بالعشوائي (الوقت والمحاولات)")
    cmp.add_argument("--bits", type=int, default=16)
    cmp.add_argument("--offset", type=int, default=None)
    cmp.add_argument("--seed", type=int, default=1)
    cmp.set_defaults(func=cmd_compare)

    pl = sub.add_parser("plan", help="وزّع لغزاً على عدة أجهزة دون تكرار")
    pl.add_argument("puzzle", type=int)
    pl.add_argument("--workers", type=int, required=True, help="عدد الأجهزة")
    pl.set_defaults(func=cmd_plan)

    t = sub.add_parser("selftest", help="اختبار ذاتي شامل")
    t.set_defaults(func=cmd_selftest)

    return p


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
