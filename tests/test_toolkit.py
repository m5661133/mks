"""
اختبارات مجموعة الأدوات. تُشغّل بـ:  python -m pytest -q   أو   python -m unittest
تعمل بلا أي تبعيات خارجية.
"""

import unittest

from puzzle import secp256k1 as ec
from puzzle.hash160 import (
    address_to_hash160,
    base58check_decode,
    base58check_encode,
    hash160,
    hash160_to_address,
)
from puzzle.kangaroo import solve
from puzzle.keys import derive, private_key_to_wif
from puzzle.linear_search import linear_search
from puzzle.puzzles import KNOWN_SOLVED, puzzle_range, search_space
from puzzle.verify import (
    verify_key_for_address,
    verify_key_for_hash160,
    verify_key_for_public_key,
)


class TestCurve(unittest.TestCase):
    def test_generator_on_curve(self):
        self.assertTrue(ec.is_on_curve(ec.G))

    def test_scalar_mult_matches_addition(self):
        p2 = ec.point_add(ec.G, ec.G)
        self.assertEqual(ec.scalar_mult(2, ec.G), p2)
        self.assertEqual(ec.scalar_mult(3, ec.G), ec.point_add(p2, ec.G))

    def test_order_gives_infinity(self):
        # N·G = نقطة اللانهاية
        self.assertIsNone(ec.scalar_mult(ec.N, ec.G))

    def test_encode_decode_roundtrip(self):
        for k in (1, 2, 12345, ec.N - 1):
            pt = ec.public_key_point(k)
            for comp in (True, False):
                enc = ec.encode_public_key(pt, compressed=comp)
                self.assertEqual(ec.decode_public_key(enc), pt)

    def test_point_negate(self):
        neg = ec.point_negate(ec.G)
        self.assertIsNone(ec.point_add(ec.G, neg))


class TestHashing(unittest.TestCase):
    def test_hash160_length(self):
        self.assertEqual(len(hash160(b"hello")), 20)

    def test_ripemd160_known_vector(self):
        # RIPEMD160("") = 9c1185a5c5e9fc54612808977ee8f548b2258d31
        from puzzle.hash160 import _ripemd160

        self.assertEqual(
            _ripemd160(b"").hex(), "9c1185a5c5e9fc54612808977ee8f548b2258d31"
        )

    def test_base58check_roundtrip(self):
        payload = bytes(range(20))
        s = base58check_encode(payload, version=0x00)
        version, back = base58check_decode(s)
        self.assertEqual(version, 0x00)
        self.assertEqual(back, payload)

    def test_address_hash160_roundtrip(self):
        h = hash160(b"anything at all")
        addr = hash160_to_address(h)
        self.assertEqual(address_to_hash160(addr), h)

    def test_bad_checksum_raises(self):
        good = base58check_encode(bytes(20))
        bad = good[:-1] + ("A" if good[-1] != "A" else "B")
        with self.assertRaises(ValueError):
            base58check_decode(bad)


class TestKnownPuzzles(unittest.TestCase):
    def test_known_addresses_match_derivation(self):
        for n, kp in KNOWN_SOLVED.items():
            idt = derive(kp.private_key)
            self.assertEqual(idt.address_compressed, kp.address_compressed, f"#{n}")

    def test_known_keys_in_range(self):
        for n, kp in KNOWN_SOLVED.items():
            lo, hi = puzzle_range(n)
            self.assertTrue(lo <= kp.private_key <= hi, f"#{n}")

    def test_puzzle_1_documented_address(self):
        self.assertEqual(
            derive(1).address_compressed, "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH"
        )

    def test_search_space(self):
        self.assertEqual(search_space(71), 1 << 70)
        self.assertEqual(puzzle_range(71), (1 << 70, (1 << 71) - 1))


class TestWIF(unittest.TestCase):
    def test_wif_known_vector(self):
        # المفتاح الخاص = 1، WIF المضغوط معروف علناً
        self.assertEqual(
            private_key_to_wif(1, compressed=True),
            "KwDiBf89QgGbjEhKnhXJuH7LrciVrZi3qYjgd9M7rFU73sVHnoWn",
        )
        self.assertEqual(
            private_key_to_wif(1, compressed=False),
            "5HpHagT65TZzG1PH3CSu63k8DbpvD8s5ip4nEB3kEsreAnchuDf",
        )


class TestLinearSearch(unittest.TestCase):
    def test_finds_key_by_address(self):
        secret = puzzle_range(16)[0] + 777
        target = derive(secret).address_compressed
        res = linear_search(secret - 200, secret + 200, [target])
        self.assertTrue(res.found)
        self.assertEqual(res.private_key, secret)

    def test_finds_key_by_hash160(self):
        secret = 999_983
        h160 = derive(secret).hash160_compressed
        res = linear_search(secret - 50, secret + 50, [h160.hex()])
        self.assertTrue(res.found)
        self.assertEqual(res.private_key, secret)

    def test_not_found_returns_false(self):
        secret = 500_000
        target = derive(secret).address_compressed
        res = linear_search(secret + 10, secret + 60, [target])
        self.assertFalse(res.found)


class TestRandomSearch(unittest.TestCase):
    def test_random_finds_key(self):
        from puzzle.keys import derive
        from puzzle.linear_search import random_search
        from puzzle.puzzles import puzzle_range

        lo, hi = puzzle_range(12)  # نطاق صغير حتى يجده بسرعة
        secret = lo + 100
        target = derive(secret).address_compressed
        res = random_search(lo, hi, [target], max_attempts=(hi - lo + 1) * 20, seed=7)
        self.assertTrue(res.found)
        self.assertEqual(res.private_key, secret)

    def test_random_gives_up(self):
        from puzzle.linear_search import random_search

        # هدف غير موجود في المجال ⇒ يستسلم بعد نفاد المحاولات
        res = random_search(2, 100, ["1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH"],
                            max_attempts=50, seed=1)
        self.assertFalse(res.found)
        self.assertEqual(res.checked, 50)


class TestKangaroo(unittest.TestCase):
    def test_solves_small_interval(self):
        a, b = puzzle_range(20)
        secret = a + 54321
        pub = ec.public_key_point(secret)
        res = solve(pub, a, b)
        self.assertTrue(res.found)
        self.assertEqual(res.private_key, secret)

    def test_solves_edge_of_interval(self):
        a, b = puzzle_range(18)
        for secret in (a, b, a + (b - a) // 2):
            pub = ec.public_key_point(secret)
            res = solve(pub, a, b)
            self.assertTrue(res.found, f"failed for {secret:x}")
            self.assertEqual(res.private_key, secret)


class TestEstimate(unittest.TestCase):
    def test_full_scan_years(self):
        from puzzle.estimate import SECONDS_PER_YEAR, analyze

        # عند معدّل = مساحة/ثانية، فحص كامل يستغرق ثانية واحدة = 1/عدد الثواني بالسنة
        r = analyze(20, search_space(20))  # keys/s == space ⇒ full scan = 1 ثانية
        self.assertAlmostEqual(r.full_scan_years, 1 / SECONDS_PER_YEAR, places=12)
        self.assertAlmostEqual(r.expected_years_to_find, r.full_scan_years / 2)

    def test_probability_capped(self):
        from puzzle.estimate import analyze

        r = analyze(10, 1e18)  # معدّل هائل مقابل نطاق صغير ⇒ احتمال = 1
        self.assertEqual(r.probability_per_year, 1.0)

    def test_ev_and_decision(self):
        from puzzle.estimate import analyze, decide

        r = analyze(71, 0.55e9, prize_btc=7.1, btc_price_usd=100_000,
                    gpu_price_usd_per_hour=0.20)
        self.assertIsNotNone(r.ev_over_cost)
        self.assertLess(r.ev_over_cost, 0.25)
        self.assertEqual(r.verdict, decide(r.ev_over_cost))

    def test_free_compute_infinite_ratio(self):
        from puzzle.estimate import analyze

        r = analyze(71, 0.55e9, prize_btc=7.1, btc_price_usd=100_000,
                    gpu_price_usd_per_hour=0.0)
        self.assertEqual(r.ev_over_cost, float("inf"))

    def test_cost_per_1e15(self):
        from puzzle.estimate import analyze

        # عند 1e12 keys/s وسعر 1$/ساعة: 1e15 مفتاح = 1000 ثانية = 1000/3600 ساعة
        r = analyze(50, 1e12, gpu_price_usd_per_hour=1.0)
        self.assertAlmostEqual(r.cost_per_1e15_keys_usd, 1000 / 3600, places=6)

    def test_decide_thresholds(self):
        from puzzle.estimate import decide

        self.assertIn("تعليمي", decide(0.1))
        self.assertIn("تحسين", decide(0.5))
        self.assertIn("توسّع", decide(2.0))


class TestBench(unittest.TestCase):
    def test_bench_runs(self):
        from puzzle.bench import benchmark_derive

        out = benchmark_derive(iterations=50)
        self.assertEqual(out["iterations"], 50)
        self.assertGreater(out["keys_per_second"], 0)


class TestDemo(unittest.TestCase):
    def test_stage1_recovers_real_puzzle_5(self):
        # المرحلة 1 يجب أن تسترجع مفتاح لغز #5 الحقيقي من عنوانه
        from puzzle.linear_search import linear_search
        from puzzle.puzzles import KNOWN_SOLVED, puzzle_range

        kp = KNOWN_SOLVED[5]
        lo, hi = puzzle_range(5)
        res = linear_search(lo, hi, [kp.address_compressed])
        self.assertTrue(res.found)
        self.assertEqual(res.private_key, kp.private_key)

    def test_lesson_walk_all_known(self):
        import contextlib
        import io

        from puzzle.demo import walk_puzzle
        from puzzle.puzzles import KNOWN_SOLVED

        for n in KNOWN_SOLVED:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                walk_puzzle(n)
            self.assertIn(f"حُلّ اللغز #{n}", buf.getvalue())

    def test_demo_runs_without_error(self):
        import contextlib
        import io

        from puzzle.demo import run_all

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            run_all(real=5, linear_bits=12, kangaroo_bits=22)
        out = buf.getvalue()
        self.assertIn("انتهى العرض", out)


class TestRangeManager(unittest.TestCase):
    def test_split_covers_without_overlap(self):
        from puzzle.rangemanager import split_range

        lo, hi = 100, 1000
        for parts in (1, 2, 3, 7, 13, 100):
            chunks = split_range(lo, hi, parts)
            # تغطية كاملة بلا فجوات ولا تداخل
            self.assertEqual(chunks[0].start, lo)
            self.assertEqual(chunks[-1].end, hi)
            for a, b in zip(chunks, chunks[1:]):
                self.assertEqual(b.start, a.end + 1)  # متلاصقة، لا تداخل
            self.assertEqual(sum(c.size for c in chunks), hi - lo + 1)

    def test_assign_disjoint(self):
        from puzzle.rangemanager import assign

        lo, hi, w = 1, 10_000, 4
        seen = set()
        for i in range(w):
            c = assign(lo, hi, i, w)
            rng = set(range(c.start, c.end + 1))
            self.assertFalse(seen & rng, "تداخل بين الأجهزة!")
            seen |= rng
        self.assertEqual(len(seen), hi - lo + 1)  # غطّت الكل

    def test_plan_puzzle(self):
        from puzzle.rangemanager import plan_puzzle
        from puzzle.puzzles import puzzle_range

        lo, hi = puzzle_range(30)
        chunks = plan_puzzle(30, 3)
        self.assertEqual(sum(c.size for c in chunks), hi - lo + 1)

    def test_ledger_resume(self):
        import tempfile

        from puzzle.rangemanager import Ledger

        with tempfile.TemporaryDirectory() as d:
            path = f"{d}/ledger.json"
            led = Ledger.create(path, 0, 999, chunk_size=100)
            self.assertEqual(led.status()["chunks_total"], 10)
            c1 = led.next_pending("gpu0")
            led.complete(c1.index)
            # أعد التحميل (محاكاة انقطاع) — يجب أن تبقى الحالة محفوظة
            led2 = Ledger.load(path)
            self.assertEqual(led2.status()["chunks_done"], 1)
            c2 = led2.next_pending("gpu0")
            self.assertNotEqual(c1.index, c2.index)  # لا يعيد نفس القطعة


class TestCreateSolve(unittest.TestCase):
    def test_create_then_solve(self):
        import contextlib
        import io
        import os
        import tempfile

        from puzzle.demo import create_puzzle, solve_challenge

        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "p.txt")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                create_puzzle(16, seed=123, out=out)
            # اقرأ العنوان المنشور من الملف
            data = dict(line.strip().split("=", 1)
                        for line in open(out, encoding="utf-8"))
            self.assertIn("address", data)
            self.assertEqual(int(data["bits"]), 16)
            buf2 = io.StringIO()
            with contextlib.redirect_stdout(buf2):
                solve_challenge(data["address"], 16)
            self.assertIn("يساوي الهدف ؟ True", buf2.getvalue())


class TestVerify(unittest.TestCase):
    def test_verify_address(self):
        self.assertTrue(
            verify_key_for_address(3, "1CUNEBjYrCn2y1SdiUMohaKUi4wpP326Lb")
        )
        self.assertFalse(
            verify_key_for_address(4, "1CUNEBjYrCn2y1SdiUMohaKUi4wpP326Lb")
        )

    def test_verify_hash160(self):
        h = derive(12345).hash160_compressed
        self.assertTrue(verify_key_for_hash160(12345, h))
        self.assertFalse(verify_key_for_hash160(12346, h))

    def test_verify_public_key(self):
        pub = derive(777).public_key_compressed
        self.assertTrue(verify_key_for_public_key(777, pub))
        self.assertFalse(verify_key_for_public_key(778, pub))


if __name__ == "__main__":
    unittest.main()
