"""docs/use-case.md quotes real output. These tests fail when the page and the committed results drift apart."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from ctb_evals.finbalance.scoring import RecordOutcome, aggregate

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "use-case.md"
RECORDS = ROOT / "results" / "per_record"
PROGRAM, DIRECT = "finbalance_A1_hidden_a.jsonl", "finbalance_direct_full.jsonl"

pytestmark = pytest.mark.skipif(
    not (PAGE.exists() and RECORDS.exists()), reason="needs a repository checkout (docs/ and results/)"
)


def _block(name: str) -> str:
    m = re.search(rf"<!-- {name}:start -->\n```json\n(.*?)```\n<!-- {name}:end -->", PAGE.read_text("utf-8"), re.S)
    assert m, f"docs/use-case.md has no block named {name}"
    return m.group(1)


def _rows(file: str) -> list[dict[str, Any]]:
    return [json.loads(line) for line in (RECORDS / file).read_text("utf-8").splitlines()]


@pytest.mark.parametrize(("block", "file"), [("summary-program", PROGRAM), ("summary-direct", DIRECT)])
def test_quoted_summaries_are_the_committed_records_aggregated(block: str, file: str) -> None:
    assert json.loads(_block(block))["summary"] == aggregate([RecordOutcome(**r) for r in _rows(file)])


def test_quoted_packet_lines_are_the_committed_ones() -> None:
    quoted = [json.loads(line) for line in _block("packet").splitlines()]
    assert quoted == [next(r for r in _rows(f) if r["record_id"] == "H000") for f in (DIRECT, PROGRAM)]


def test_quoted_answer_is_the_committed_file() -> None:
    answer = ROOT / "team_outputs" / "finbalance" / "direct" / "rest103" / "H000.json"
    assert json.loads(_block("answer")) == json.loads(answer.read_text("utf-8"))


def test_counts_in_the_table() -> None:
    page = PAGE.read_text("utf-8")
    cols = []
    for file in (PROGRAM, DIRECT):
        clean = [r for r in _rows(file) if not r["inconsistent"]]
        right = [r for r in clean if r["bs_exact"]]
        cols.append(
            (
                len(clean),
                sum(r["n_expected"] for r in clean),
                len(right),
                sum(not r["entries_exact_strict"] for r in right),
                sum(r["tp_lax"] for r in clean),
                sum(r["tp_strict"] for r in clean),
            )
        )
    (n, expected, *program), (n2, expected2, *direct) = cols
    assert (n, expected) == (n2, expected2)
    assert f"| Clean packets ({n}) |" in page
    labels = [
        "Balance sheet exact",
        "Of those, with at least one entry",
        "citations ignored (of",
        "citations included (of",
    ]
    for label, a, b in zip(labels, program, direct, strict=True):
        row = next(line for line in page.splitlines() if line.startswith("| ") and label in line and "`" not in line)
        assert row.endswith(f"| {a:,} | {b:,} |"), row
    assert page.count(f"(of {expected:,})") == 2
