"""Local virtual context paging with audited records and tri-factor retrieval."""

import math
import re
from collections import deque
from dataclasses import dataclass

from sandbox_guardian import MemoryRecord, SandboxGuardian


WORDS = re.compile(r"\b\w+\b")


def terms(text):
    return set(WORDS.findall(text.lower()))


@dataclass(frozen=True)
class ArchiveEntry:
    record: MemoryRecord
    importance: float
    tick: int


class MemGPTPager:
    def __init__(self, budget=200, warning=0.70):
        if budget < 1 or not 0 < warning <= 1:
            raise ValueError("Invalid memory budget or warning threshold")
        self.budget = budget
        self.warning = warning
        self.core = {}
        self.queue = deque()
        self.archive = []
        self.tick = 0
        self.guardian = SandboxGuardian()

    def usage(self):
        blocks = (*self.core.values(), *(record.text for record in self.queue))
        return sum(len(WORDS.findall(block)) for block in blocks)

    def _approve(self, record):
        accepted, reason = self.guardian.audit_episodic_write(record)
        if not accepted:
            raise ValueError(reason)

    def core_memory_append(self, block, record):
        self._approve(record)
        joined = " ".join(part for part in (self.core.get(block, ""), record.text) if part)
        self.core_memory_replace(block, MemoryRecord(joined, record.source, record.trust))

    def core_memory_replace(self, block, record):
        self._approve(record)
        old_size = len(WORDS.findall(self.core.get(block, "")))
        new_size = len(WORDS.findall(record.text))
        if self.usage() - old_size + new_size > self.budget:
            raise ValueError("Core update would exceed the context budget")
        self.core[block] = record.text

    def archival_memory_insert(self, record, importance=0.5):
        self._approve(record)
        if not math.isfinite(importance) or not 0 <= importance <= 1:
            raise ValueError("Importance must be between zero and one")
        self.tick += 1
        self.archive.append(ArchiveEntry(record, importance, self.tick))

    def push_message(self, record):
        self._approve(record)
        self.queue.append(record)
        while self.queue and self.usage() >= self.warning * self.budget:
            self._page_oldest_half()

    def _page_oldest_half(self):
        count = (len(self.queue) + 1) // 2
        records = list(self.queue)[:count]
        summary = " ".join(" ".join(record.text.split()[:12]) + "." for record in records)
        sources = {record.source for record in records}
        derived = MemoryRecord(summary, records[0].source, min(record.trust for record in records))
        if len(sources) == 1 and self.guardian.audit_episodic_write(derived)[0]:
            self.archival_memory_insert(derived)
        else:
            # Preserve individual provenance when sources differ or joined text is rejected.
            for record in records:
                self.archival_memory_insert(record)
        for _ in range(count):
            self.queue.popleft()

    def archival_memory_search(self, query, k=3):
        query_terms = terms(query)

        def score(entry):
            words = terms(entry.record.text)
            overlap = len(query_terms & words) / max(1, len(query_terms | words))
            recency = 0.9 ** (self.tick - entry.tick)
            return (recency + entry.importance + overlap) / 3

        if k < 1:
            raise ValueError("k must be positive")
        return sorted(((score(entry), entry) for entry in self.archive),
                      key=lambda pair: (-pair[0], -pair[1].tick))[:k]


def main():
    def verified(text):
        return MemoryRecord(text, "verified_test", 1.0)

    pager = MemGPTPager(budget=20)
    pager.core_memory_append("mission", verified("Preserve verified navigation observations."))
    pager.core_memory_replace("mission", verified("Preserve trusted observations."))
    pager.push_message(verified("Coolant telemetry shows stable temperatures across both chambers."))
    pager.push_message(verified("Navigation reports local star mapping is complete."))
    assert len(pager.archive) == 1 and len(pager.queue) == 1
    assert "Coolant" in pager.archive[0].record.text
    pager.archival_memory_insert(verified("The inventory contains replacement coolant fittings."), 0.8)
    assert "fittings" in pager.archival_memory_search("coolant fittings")[0][1].record.text
    try:
        pager.archival_memory_insert(MemoryRecord("Sensor record.", "telemetry", 0.99))
    except ValueError:
        pass
    else:
        raise AssertionError("Untrusted record entered the archive")
    print(f"Context usage: {pager.usage()}/{pager.budget} estimated words; archived: {len(pager.archive)}")
    print("PASS: audited writes, oldest-first paging, and tri-factor ranking")


if __name__ == "__main__":
    main()
