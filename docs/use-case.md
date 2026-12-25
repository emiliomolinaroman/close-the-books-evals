# Use case: checking a close agent on packets it has not seen

One concrete use of this repository, run end to end on 9 November 2026 with the committed
code and the outputs under `team_outputs/`. Every figure below was printed by the commands
shown, and `tests/test_use_case.py` fails if this page and the committed results stop
agreeing.

## The situation

A finance team wants an agent to prepare the journal entries of the month-end close. Before
trusting it, two questions need an answer on packets the agent has not seen. Does the
balance sheet come out exact? And can each entry be traced to the documents that support
it? The second question is the one an auditor asks, and a balance that comes out right
does not answer it.

There are two ways to put the model to work: have it write a program that answers every
packet, or have it read each packet and answer directly. The same scorer grades both.

## What goes in

- **The packets.** Hidden split A of FinBalance: 143 packets from a generator seed the
  agents never saw, 120 clean and 23 with a planted contradiction. `ctb fetch` clones the
  benchmark at a pinned commit and `ctb finbalance build` rebuilds the split. Nothing from
  the dataset is stored in this repository.
- **A program.** `team_outputs/finbalance/A1/run.py`, written by one Claude Code agent with
  no preparation. It reads packets and writes answers, with no network and no model calls.
- **Direct answers.** One JSON file per packet under `team_outputs/finbalance/direct/`,
  written by agents that read the packets as text with no shell, code or calculator: 40
  packets in `sample40_trial2` and the other 103 in `rest103`.

## Steps

```bash
pip install -e ".[dev]"
ctb fetch finbalance --data data                        # git clone at the pinned commit
ctb finbalance build --data data --out work/finbalance  # examples, public and hidden splits, answer keys

# The program, executed on the 143 packets in a temporary folder with networking disabled
ctb finbalance score --split hidden_a \
    --program team_outputs/finbalance/A1/run.py --records work/a1.jsonl

# The direct answers: one JSON per packet, same key, same rules
ctb finbalance score --split hidden_a \
    --answer-dir team_outputs/finbalance/direct/sample40_trial2 team_outputs/finbalance/direct/rest103 \
    --records work/direct.jsonl
```

None of these commands calls a model or needs an API key.

## What comes out

Each `score` prints a summary and, with `--records`, writes one line per packet.

The program of team A1:

<!-- summary-program:start -->
```json
{
 "summary": {
  "n": 143,
  "n_clean": 120,
  "n_inconsistent": 23,
  "accuracy": 0.846,
  "bs_exact": 0.833,
  "entry_f1_lax": 0.978,
  "entry_f1_strict": 0.879,
  "entries_exact_lax": 0.833,
  "inconsistency_recall": 1.0,
  "inconsistency_code_accuracy": 0.913,
  "false_alarms": 0,
  "missing": 0
 },
 "seconds": 0.13,
 "error": "",
 "wrote_to_program_dir": []
}
```
<!-- summary-program:end -->

The direct answers:

<!-- summary-direct:start -->
```json
{
 "summary": {
  "n": 143,
  "n_clean": 120,
  "n_inconsistent": 23,
  "accuracy": 0.769,
  "bs_exact": 0.75,
  "entry_f1_lax": 0.913,
  "entry_f1_strict": 0.568,
  "entries_exact_lax": 0.642,
  "inconsistency_recall": 0.957,
  "inconsistency_code_accuracy": 0.87,
  "false_alarms": 0,
  "missing": 0
 },
 "unparseable": []
}
```
<!-- summary-direct:end -->

| | Program (A1) | Direct answers |
|---|---|---|
| Packet fully right (`accuracy`) | 84.6% | 76.9% |
| Balance sheet exact, clean packets (`bs_exact`) | 83.3% | 75.0% |
| Entries right, citations ignored (`entry_f1_lax`) | 0.978 | 0.913 |
| Entries right with the key's citations (`entry_f1_strict`) | 0.879 | 0.568 |
| Contradiction code exact (`inconsistency_code_accuracy`) | 91.3% | 87.0% |

A1 is one of eight programs. The README reports the mean of the eight (82.6% fully right),
with standard errors.

The two per-record files are the ones committed in this repository, byte for byte. Both
commands print nothing:

```bash
cmp work/a1.jsonl results/per_record/finbalance_A1_hidden_a.jsonl
cmp work/direct.jsonl results/per_record/finbalance_direct_full.jsonl
```

### One packet read closely

`H000` is the first packet of the split: the July close of a clinic, in six documents (an
opening trial balance, a vendor invoice, a customer invoice, an expense receipt, a vendor
statement and a bank statement). The key has three entries.

The direct answer, as committed in `team_outputs/finbalance/direct/rest103/H000.json`:

<!-- answer:start -->
```json
{"has_inconsistency": false, "inconsistency_codes": [], "inconsistency_notes": [],
 "entries": [
  {"doc_refs": ["D003"], "debit_account": "Office Supplies Expense", "credit_account": "Accounts Payable", "amount": 2226.47},
  {"doc_refs": ["D002"], "debit_account": "Accounts Receivable", "credit_account": "Service Revenue", "amount": 6990.35},
  {"doc_refs": ["D004", "D006"], "debit_account": "Travel Expense", "credit_account": "Cash", "amount": 142.77}
 ],
 "balance_sheet": {
  "assets": {"Cash": 29701.72, "Accounts Receivable": 12292.61},
  "liabilities": {"Accounts Payable": 3466.25},
  "equity": {"Owner's Equity": 33906.97, "Retained Earnings": 4621.11}
 }}
```
<!-- answer:end -->

The scorer's line for that packet, first for the direct answer and then for the program:

<!-- packet:start -->
```json
{"record_id": "H000", "inconsistent": false, "answered": true, "flagged": false, "correct": true, "bs_exact": true, "codes_exact": false, "entries_exact_lax": true, "entries_exact_strict": false, "tp_lax": 3, "tp_strict": 2, "n_expected": 3, "n_predicted": 3}
{"record_id": "H000", "inconsistent": false, "answered": true, "flagged": false, "correct": true, "bs_exact": true, "codes_exact": false, "entries_exact_lax": true, "entries_exact_strict": true, "tp_lax": 3, "tp_strict": 3, "n_expected": 3, "n_predicted": 3}
```
<!-- packet:end -->

Both are fully right: accounts, amounts and balance sheet are those of the key
(`correct`, `bs_exact`, `tp_lax` 3 of 3). They differ in `tp_strict`, the entries that
also cite the key's documents: 3 for the program, 2 for the direct answer. The third entry
of the direct answer, a travel expense paid in cash, cites the receipt and the bank
statement (`D004`, `D006`). The key cites the receipt alone. The task statement allows the
extra document ("support-only docs may also be included when needed") and the key never
uses that option.

`H000` is not an exception. Counted from the two per-record files:

| Clean packets (120) | Program (A1) | Direct answers |
|---|---|---|
| Balance sheet exact | 100 | 90 |
| Of those, with at least one entry that does not match the key once citations count | 47 | 68 |
| Entries matching the key, citations ignored (of 1,862) | 1,810 | 1,672 |
| Entries matching the key, citations included (of 1,862) | 1,626 | 1,040 |

## What it changes

A single figure, 84.6% against 76.9% fully right, would have hidden where the two ways of
working differ most. On accounts and amounts they are close (0.978 and 0.913). On
citations they are not (0.879 and 0.568): the direct answers mostly get accounts and
amounts right and then cite other documents than the key does. The per-record file says
which packets to open to see it.

That observation is what the rest of the study tests. Two pre-registered follow-ups on 40
of these packets separate the possible causes (three solved examples, being told how
answers are scored, a published skill, and notes the agent wrote itself after checked
practice). Their results are in the README, under "What the evidence supports".

Cost points the same way at volume. The program answered the 143 packets in 0.13 seconds
on a laptop; the README puts writing one program at about $4 and answering directly at
$0.17 to $0.22 per packet.

## Score your own

```bash
ctb finbalance score --split hidden_a --program path/to/run.py           # python run.py records.jsonl out.json
ctb finbalance score --split public --predictions predictions.json      # {record_id: answer}
ctb finbalance score --split hidden_a --answer-dir my_answers \
    --sample experiments/2026-11/sample_40.json                          # only the 40 packets of the follow-ups
```

An answer has the shape of the `H000` file above. The task statement the agents received is
in `prompts/finbalance_task_en.md`.

## What this case does not show

- **One program of eight, and one direct answer per packet.** The comparison with standard
  errors, the other seven programs and the run-to-run variance between teams are in the
  README and in `results/RESULTS.md`.
- **Why the citations differ.** The program's author had 30 solved examples to check
  against and the direct agents had none. This page shows the gap; the follow-ups test its
  causes.
- **Exact citation matching is strict by design.** An entry that cites the key's documents
  plus one more counts as a miss in `entry_f1_strict`. `results/RESULTS.md` also reports an
  F1 that accepts extra documents (0.73 for the direct answers, 0.91 for the code teams).
  `ctb reproduce` computes it; `score` does not.
- **Messy documents.** FinBalance packets come from templates, which is part of why a
  parser works. Nothing here speaks about scans or real paperwork.
- **A security boundary.** The scorer disables ordinary Python networking for the program
  it runs. For code you do not trust, use a container (`docs/methodology.md`).
