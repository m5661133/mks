"""
مدير النطاقات — توزيع البحث على عدة أجهزة دون تكرار، مع حفظ التقدّم واستئنافه.

جزءان:
  1) القسمة الرياضية (assign): كل جهاز يأخذ شريحة منفصلة من النطاق. لا حاجة
     لأي تنسيق بينهم — عدم التكرار مضمون رياضياً. يكفي أن يعرف كل جهاز رقمه
     (worker_index) والعدد الكلي (worker_count).
  2) دفتر التقدّم (Ledger): يقسّم شريحة الجهاز إلى قطع صغيرة، يسجّل ما اكتمل
     في ملف JSON، فيمكن الاستئناف بعد انقطاع دون إعادة أي قطعة.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass

from .puzzles import puzzle_range


@dataclass(frozen=True)
class Chunk:
    index: int
    start: int
    end: int  # شامل

    @property
    def size(self) -> int:
        return self.end - self.start + 1


def split_range(lo: int, hi: int, parts: int) -> list[Chunk]:
    """قسّم [lo, hi] إلى `parts` قطعة متجاورة غير متداخلة تغطي كل النطاق."""
    if parts < 1:
        raise ValueError("عدد القطع يجب أن يكون ≥ 1")
    if lo > hi:
        raise ValueError("نطاق غير صالح")
    total = hi - lo + 1
    if parts > total:
        parts = total
    base = total // parts
    rem = total % parts  # القطع الأولى تأخذ مفتاحاً إضافياً
    chunks: list[Chunk] = []
    cur = lo
    for i in range(parts):
        size = base + (1 if i < rem else 0)
        chunks.append(Chunk(i, cur, cur + size - 1))
        cur += size
    assert cur - 1 == hi, "خطأ في التغطية"
    return chunks


def assign(lo: int, hi: int, worker_index: int, worker_count: int) -> Chunk:
    """أعِد شريحة جهاز واحد (worker_index من 0). عدم التداخل مضمون."""
    if not (0 <= worker_index < worker_count):
        raise ValueError("worker_index خارج المدى")
    return split_range(lo, hi, worker_count)[worker_index]


def plan_puzzle(n: int, worker_count: int) -> list[Chunk]:
    """قسّم نطاق اللغز رقم n على عدد الأجهزة."""
    lo, hi = puzzle_range(n)
    return split_range(lo, hi, worker_count)


# ---------------------------------------------------------------------------
# دفتر التقدّم: حفظ/استئناف، ومنع إعادة القطع المكتملة
# ---------------------------------------------------------------------------
class Ledger:
    """دفتر JSON يقسّم نطاقاً إلى قطع ويتتبّع حالة كل قطعة (pending/done)."""

    def __init__(self, path: str):
        self.path = path
        self.data = {"start": 0, "end": 0, "chunk_size": 0, "chunks": {}}

    @classmethod
    def create(cls, path: str, start: int, end: int, chunk_size: int) -> "Ledger":
        led = cls(path)
        n_chunks = (end - start + 1 + chunk_size - 1) // chunk_size
        chunks = {}
        cur = start
        for i in range(n_chunks):
            c_end = min(cur + chunk_size - 1, end)
            chunks[str(i)] = {"start": cur, "end": c_end, "status": "pending",
                              "worker": None}
            cur = c_end + 1
        led.data = {"start": start, "end": end, "chunk_size": chunk_size,
                    "chunks": chunks}
        led.save()
        return led

    @classmethod
    def load(cls, path: str) -> "Ledger":
        led = cls(path)
        with open(path, encoding="utf-8") as f:
            led.data = json.load(f)
        return led

    def save(self) -> None:
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.path)  # كتابة ذرّية (لا يتلف الملف عند الانقطاع)

    def next_pending(self, worker: str | None = None) -> Chunk | None:
        """أعِد أول قطعة معلّقة وعلّمها in_progress (لا تُعطى لجهاز آخر)."""
        for idx, c in sorted(self.data["chunks"].items(), key=lambda kv: int(kv[0])):
            if c["status"] == "pending":
                c["status"] = "in_progress"
                c["worker"] = worker
                self.save()
                return Chunk(int(idx), c["start"], c["end"])
        return None

    def complete(self, index: int) -> None:
        self.data["chunks"][str(index)]["status"] = "done"
        self.save()

    def status(self) -> dict:
        chunks = self.data["chunks"].values()
        total = len(chunks)
        done = sum(1 for c in chunks if c["status"] == "done")
        pending = sum(1 for c in chunks if c["status"] == "pending")
        in_prog = total - done - pending
        keys_total = self.data["end"] - self.data["start"] + 1
        keys_done = sum((c["end"] - c["start"] + 1)
                        for c in chunks if c["status"] == "done")
        return {
            "chunks_total": total,
            "chunks_done": done,
            "chunks_in_progress": in_prog,
            "chunks_pending": pending,
            "percent_keys_done": round(100 * keys_done / keys_total, 4)
            if keys_total else 0.0,
        }
