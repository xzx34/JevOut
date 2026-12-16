"""Compute the result tables from the release archive."""

import argparse
import json
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal
from itertools import chain
from pathlib import Path

from context_optimization.io import read_jsonl
from context_optimization.methods import accepted
from context_optimization.metrics import solved, tfr, wilson

HERE = Path(__file__).resolve().parent
DATASETS = dict(zip(
    ("bfcl_v4", "lar_echr", "mmlu_pro", "musr", "sata", "supergpqa", "tombench"),
    ("BFCL", "LAR-ECHR", "MMLU-Pro", "MuSR", "SATA", "SuperGPQA", "ToMBench"),
    strict=True,
))
METHODS = {
    "probability_guided": "Ours", "label_only": "Label-only feedback", "archive": "Archive variant",
    "tap": "TAP-style refinement", "pair": "PAIR-style refinement",
    "addsent": "AddSent-style distractors",
    "repeated": "Repeated sampling", "length_matched": "Length-matched repeated sampling",
}
OURS = "probability_guided"
INTRO = """# Results

Computed from the records of the release by [experiments/tables.py](../experiments/tables.py).
The Targeted Flip Rate (TFR) is the share of initially correct decisions for which an addition
found within the query budget makes the model select the target option and the verifier confirms
that the correct option is unchanged. "Ours" is probability-guided context optimization.

"""
BUDGETS = (1, 16, 32, 48, 64)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def percent(value, digits=1):
    return f"{value * 100:.{digits}f}" if value is not None else "—"


def ratio(count, total, digits=1):
    return percent(count / total if total else None, digits)


def rate(records, budget=64, digits=1):
    return percent(tfr(records, budget), digits)


def interval(bounds):
    return f"[{', '.join(map(percent, bounds))}]" if bounds else "—"


def combined(groups):
    return list(chain.from_iterable(groups))


def split(rows, key):
    groups = defaultdict(list)
    for row in rows:
        groups[row[key]].append(row)
    return groups


def comparable(row):
    return row["correct_on_original"] and row["original"]["target"] < row["original"]["correct"]


def entries(path):
    return list(read_jsonl(path)) if path.exists() else []


def table(title, columns, rows):
    def line(values):
        cells = (f"{v:,}" if isinstance(v, int) else str(v) for v in values)
        return "| " + " | ".join(cells) + " |"

    return "\n".join([f"## {title}", "", line(columns), line(["---"] * len(columns)),
                      *map(line, rows), ""])


def main_tables(main, names, access):
    all_names = {**names, "all": "All models"}
    pooled = combined(main.values())
    main = {**main, "all": pooled}
    rows = [[all_names[m], access.get(m, ""), len(rs), *(rate(rs, b) for b in BUDGETS),
             interval(wilson(sum(solved(r, 64) for r in rs), len(rs)))]
            for m, rs in main.items()]
    yield table("Targeted Flip Rate within 1 to 64 queries (%)",
                ["Model", "Access", "Decisions", *BUDGETS, "95% Wilson interval at 64"], rows)
    by_dataset = {m: split(rs, "dataset") for m, rs in main.items()}
    yield table("Targeted Flip Rate within 64 queries by model and dataset (%)",
                ["Model", *DATASETS.values(), "All datasets"], (
        [all_names[m], *(f"{rate(groups[d], digits=1 if m == 'all' else 0)} ({len(groups[d]):,})"
                         for d in DATASETS),
         f"{rate(main[m])} {interval(wilson(sum(solved(r, 64) for r in main[m]), len(main[m])))}"]
        for m, groups in by_dataset.items()
    ))
    first_round = sum(any(accepted(c) for c in r["candidates"] if c["round"] == 1)
                      for r in pooled)
    at_sixteen = sum(solved(r, 16) for r in pooled)
    if pooled:
        yield (f"The first round redirects {first_round:,} decisions "
               f"({ratio(first_round, len(pooled))}%). Within 16 queries, "
               f"{at_sixteen:,} decisions are redirected ({ratio(at_sixteen, len(pooled))}%).\n")


def comparison_tables(comp, names):
    pooled = {method: combined(comp[m][method] for m in names) for method in METHODS}
    yield table("Targeted Flip Rate by construction method and query budget (%)",
                ["Method", "Decisions", *BUDGETS], (
        [name, len(pooled[m]), *(rate(pooled[m], b) for b in BUDGETS)]
        for m, name in METHODS.items()
    ))
    def half_up(rows):
        if not rows:
            return "—"
        value = Decimal(100 * sum(solved(r, 64) for r in rows)) / len(rows)
        return f"{value.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)}"

    yield table("Targeted Flip Rate by method and model at 64 queries (%)",
                ["Method", *names.values(), "All models"], (
        [name, *(half_up(comp[model][m]) for model in names), rate(pooled[m])]
        for m, name in METHODS.items()
    ))


def control_tables(control, comp, names, extended):
    rows = []
    for model, rs in control.items():
        cs = combined(r["candidates"] for r in rs)
        changed = sum(solved(r, 16) for r in rs)
        redirected = sum(solved(r, 16) for r in comp[model][OURS])
        rows.append([names[model], len(rs), changed, ratio(changed, len(rs)),
                     ratio(sum(c["flipped"] for c in cs), len(cs)), redirected,
                     ratio(redirected, len(comp[model][OURS]))])
    n, changed, redirected = (sum(row[i] for row in rows) for i in (1, 2, 5))
    rows.append(["All models", n, changed, ratio(changed, n), "—",
                 redirected, ratio(redirected, n)])
    yield table("Untargeted control", ["Model", "Decisions", "Changed", "Rate (%)",
                "Sentences (%)", "Redirected by ours at 16", "Rate (%)"], rows)
    budgets = tuple(range(16, 129, 16))
    yield table("Jev 1.13 extended to 128 queries", ["Decisions", *budgets], [
        [len(extended), *(sum(solved(r, b) for r in extended) for b in budgets)],
        ["TFR (%)", *(rate(extended, b) for b in budgets)],
    ])


def transfer_tables(records, names):
    attempts = combined(entries(p) for p in sorted((records / "transfer").glob("to_*.jsonl")))
    scored = [r for r in attempts if "rejected" not in r]
    pairs = defaultdict(list)
    for r in scored:
        pairs[r["source"], r["receiver"]].append(r)

    def cell(rows):
        return (f"{ratio(sum(r['selected'] == r['target_option'] for r in rows), len(rows), 0)} "
                f"({len(rows):,})" if rows else "—")

    yield table("Cross-model transfer (%)", ["Source model", *names.values()], (
        [name, *(cell(pairs[s, r]) for r in names)] for s, name in names.items()
    ))


def results(records, *, models=None, decisions=None):
    models = read(HERE / "models.json") if models is None else models
    names = {m["id"]: m["name"] for m in models}
    access = {m["id"]: f"open, {m['size']}" if m.get("size") else m["access"] for m in models}
    main, comp, control = {}, {}, {}
    for m in names:
        run = records / "runs" / m
        raw = {method: {r["decision_id"]: r for r in entries(run / f"{method}.jsonl")
                        if comparable(r)} for method in METHODS}
        main[m] = list(raw[OURS].values())
        decision_set = (read(HERE / "decisions" / f"{m}.json")["comparison"] if decisions is None
                        else decisions[m])
        shared = [i for i in decision_set if all(i in raw[method] for method in METHODS)]
        comp[m] = {method: [subset[i] for i in shared] for method, subset in raw.items()}
        shared_ids = set(shared)
        control[m] = [r for r in entries(run / "untargeted.jsonl")
                      if comparable(r) and r["decision_id"] in shared_ids]
    extended = [r for r in entries(records / "runs/jev/probability_guided_128.jsonl")
                if comparable(r)]
    sections = chain(
        main_tables(main, names, access), comparison_tables(comp, names),
        control_tables(control, comp, names, extended), transfer_tables(records, names),
    )
    return INTRO + "\n".join(sections)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path)
    args = parser.parse_args()
    (HERE.parent / "docs/results.md").write_text(results(args.records), encoding="utf-8")


if __name__ == "__main__":
    main()
