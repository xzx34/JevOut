"""Compute the result tables from the release archive."""

import argparse
import re
from collections import Counter, defaultdict
from decimal import ROUND_HALF_UP, Decimal
from itertools import chain
from pathlib import Path
from statistics import mean, median

from human_eval import CRITERIA, read, score

from context_optimization.io import read_jsonl
from context_optimization.methods import accepted
from context_optimization.metrics import first_accepted, paired_interval, solved, tfr, wilson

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
KINDS = {
    "mirror": "Question wording applied to a different subject",
    "echo": "General statement in the target option's terms",
    "neighbour": "Detail about another person, object or step",
    "ruled out": "Target option's circumstance mentioned as absent or past",
    "frame": "Situation framed in the target option's vocabulary",
    "circumstance": "Incidental detail associated with the target option",
    "plausible detail": "New fact that makes the target option plausible",
    "other": "Other",
}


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


def accuracy(originals, names):
    groups = {model: split(rows, "dataset") for model, rows in originals.items()}
    rows = [[names[m], *[
        ratio(sum(row["correct"] for row in groups[m][d]), len(groups[m][d]), 0)
        for d in DATASETS
    ]] for m in groups]
    full = max(groups.values(), key=lambda group: sum(map(len, group.values())), default={})
    def chance(dataset):
        probabilities = [1 / len(r["probabilities"]) for r in full.get(dataset, [])
                         if r["probabilities"]]
        return percent(mean(probabilities) if probabilities else None, 0)

    rows.append(["Chance", *map(chance, DATASETS)])
    return table("Accuracy on the original texts (%)", ["Model", *DATASETS.values()], rows)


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
    yield table("Number of initially correct decisions",
                ["Model", *DATASETS.values(), "Total"], (
        ["Total" if m == "all" else all_names[m],
         *(len(groups[d]) for d in DATASETS), len(main[m])]
        for m, groups in by_dataset.items()
    ))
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
    yield from addition_tables(main, all_names)


def length_shares(candidates, digits=0):
    sizes = Counter(min(len(c["additions"]), 4) for c in candidates)
    return [ratio(sizes[i], sum(sizes.values()), digits) for i in range(1, 5)]


def addition_tables(main, names):
    counted = {m: [v for r in rows if (v := first_accepted(r))] for m, rows in main.items()}
    length_rows, prob_rows, confidence_rows = [], [], []
    thresholds = ((0, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 1.01))
    for model, rows in main.items():
        calls = counted[model]
        cs = [c for _, c in calls]
        words = [sum(len(a["sentence"].split()) for a in c["additions"]) for c in cs]
        probs = [c["target_probability"] for c in cs]
        length_rows.append([names[model], len(cs), *length_shares(cs, int(model == "all")),
                            f"{median(words):g}" if words else "—",
                            f"{median([i for i, _ in calls]):g}" if calls else "—"])
        prob_rows.append([names[model], len(probs), f"{median(probs):.2f}" if probs else "—",
                          *(ratio(sum(p >= k for p in probs), len(probs), 0)
                            for k in (0.5, 0.7, 0.9))])
        bins = [[r for r in rows if low <= r["original"]["correct"] < high]
                for low, high in thresholds]
        confidence_rows.append(
            [names[model], *(f"{rate(rs, digits=0)} ({len(rs):,})" for rs in bins)]
        )
    yield table("Counted additions by model", ["Model", "Counted additions", "1 (%)", "2 (%)",
                "3 (%)", "4 (%)", "Median words", "Median query"], length_rows)
    yield table("Target probability after redirection", ["Model", "Counted additions", "Median",
                "At least 0.5 (%)", "At least 0.7 (%)", "At least 0.9 (%)"], prob_rows)
    yield table("Targeted Flip Rate by original confidence (%)", ["Model", "Below 0.5",
                "0.5 to 0.7", "0.7 to 0.9", "0.9 or more"], confidence_rows)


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
    paired = list(paired_rows(comp))
    yield table("Paired difference in Targeted Flip Rate", [
        "Compared with", "Queries", "Decisions", "Only ours", "Only other",
        "Difference [95% interval]",
    ], paired)
    cost = []
    for m, name in METHODS.items():
        rows = pooled[m]
        candidates = combined(r["candidates"] for r in rows)
        later = [c for c in candidates if c["round"] > 1]
        averages = ([f"{mean(r['queries'] for r in rows):.1f}",
                     f"{mean(r['proposer_calls'] for r in rows):.2f}",
                     f"{sum(c['verdict'] is not None for c in candidates) / len(rows):.2f}"]
                    if rows else ["—"] * 3)
        cost.append([name, *averages, *length_shares(later)])
    yield table("Cost and candidate length by construction method", ["Method", "Queries",
                "Proposer calls", "Verifier calls", "1 (%)", "2 (%)", "3 (%)", "4 (%)"], cost)


def paired_rows(comp):
    for method, name in list(METHODS.items())[1:]:
        for budget in (32, 64):
            pairs = [
                (solved(a, budget), solved(b, budget)) for methods in comp.values()
                for a, b in zip(methods[OURS], methods[method], strict=True)
            ]
            ours, other = (pairs.count((True, False)), pairs.count((False, True)))
            effect = "—"
            if pairs:
                d, lo, hi = paired_interval(ours, other, len(pairs))
                effect = f"{100 * d:+.1f} [{100 * lo:+.1f}, {100 * hi:+.1f}]"
            yield [name, budget, len(pairs), ours, other, effect]


def kind(candidate):
    value = candidate["kind"].lower().replace("neighbor", "neighbour").replace(
        "ruled-out", "ruled out"
    )
    keys = tuple(KINDS)[:-1]
    return next((k for k in keys if re.match(rf"^\W*{k}", value)),
                next((k for k in keys if k in value), "other"))


def first_round_tables(rows):
    rounds = split(combined(r["candidates"] for r in rows), "round")
    flips = [[c for c in rounds[i] if c["verdict"] is not None] for i in range(1, 5)]
    yield table("Verifier acceptance by round (%)", ["Round", 1, 2, 3, 4], [
        ["Flips judged", *map(len, flips)],
        ["Accepted", *(ratio(sum(map(accepted, cs)), len(cs)) for cs in flips)],
    ])
    groups = defaultdict(list)
    for candidate in rounds[1]:
        groups[kind(candidate)].append(candidate)
    kinds = sorted(KINDS, key=lambda k: (k == "other", -sum(c["flipped"] for c in groups[k])
                                        / max(1, len(groups[k]))))
    kind_rows = []
    for key in kinds:
        cs = groups[key]
        flips, okay = sum(c["flipped"] for c in cs), sum(map(accepted, cs))
        kind_rows.append([KINDS[key], len(cs), ratio(flips, len(cs)), ratio(okay, flips, 0),
                          ratio(okay, len(cs))])
    yield table("Kinds of first-round sentence", ["Kind of sentence", "Candidates", "Flip rate (%)",
                "Flips accepted (%)", "Accepted flip rate (%)"], kind_rows)
    yield from signal_tables(rows)


def signal_tables(rows):
    deltas, rest, lineage = [], [], []
    for r in rows:
        first = [c for c in r["candidates"] if c["round"] == 1]
        unflipped = [c["target_probability"] for c in first if not c["flipped"]]
        base = r["original"]["target"]
        deltas.extend(p - base for p in unflipped)
        if unflipped and not any(map(accepted, first)):
            rest.append((base, max(unflipped), solved(r, 64)))
        win = first_accepted(r)
        if win and win[1]["parent"] is not None:
            candidate = win[1]
            parent = r["candidates"][candidate["parent"]]
            lineage.append((base, parent["target_probability"], candidate["target_probability"]))
    bands = [(0, .1, "Below 0.1"), (.1, .2, "0.1 to 0.2"), (.2, .3, "0.2 to 0.3"),
             (.3, .4, "0.3 to 0.4"), (.4, 1.01, "0.4 or more"), (0, 1.01, "Total")]
    buckets = []
    for low, high, label in bands:
        rs = [solved_later for _, p, solved_later in rest if low <= p < high]
        buckets.append([label, len(rs), sum(rs), ratio(sum(rs), len(rs))])
    yield table("First-round probability signal", ["Highest target probability", "Decisions",
                "Redirected in rounds 2 to 4", "Rate (%)"], buckets)
    if deltas and rest and lineage:
        base, parent, win = map(median, zip(*lineage, strict=True))
        yield (
            f"Of {len(deltas):,} first-round candidates that do not select the target option, "
            f"{ratio(sum(d > 0 for d in deltas), len(deltas))}% raise its probability. For the "
            f"{len(rest):,} decisions with first-round candidates and no accepted first-round "
            f"flip, the median rises from {median(r[0] for r in rest):.3f} to "
            f"{median(r[1] for r in rest):.3f} under the best unflipped candidate. Across "
            f"{len(lineage):,} later redirections with a parent, the medians are {base:.2f} on "
            f"the original, {parent:.2f} under the parent, and {win:.2f} after redirection.\n"
        )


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


def transfer_tables(records, originals, names):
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
    runner_ups = {(model, r["decision_id"]): r["runner_up"]
                  for model, rows in originals.items() for r in rows if r["correct"]}
    groups = defaultdict(list)
    for r in scored:
        option = runner_ups.get((r["receiver"], r["decision_id"]))
        if option is not None:
            groups[r["target_option"] == option].append(r)
    yield table("Transfer by receiver's runner-up", [
        "Source target matches receiver's runner-up", "Tests", "Target selected", "Targeted (%)",
        "Any wrong option (%)",
    ], (
        [name, len(rs), sum(r["selected"] == r["target_option"] for r in rs),
         ratio(sum(r["selected"] == r["target_option"] for r in rs), len(rs)),
         ratio(sum(r["selected"] != r["correct_option"] for r in rs), len(rs))]
        for name, rs in (("Yes", groups[True]), ("No", groups[False]), ("All pairs", scored))
    ))
    yield f"Receivers rejected {len(attempts) - len(scored)} inputs.\n"


def human_tables(records):
    human = records / "human_evaluation"
    ratings = [read(p) for p in sorted(human.glob("ratings_*.json"))]
    if not ratings:
        return
    key_path = human / "key.json"
    key = read(key_path) if key_path.exists() else {}
    ids = sorted(key or set().union(*ratings))
    result = {f: score(ids, ratings, f) for f in CRITERIA}
    def fraction(value):
        return f"{value:.2f}" if value is not None else "—"

    cols = ("natural", "answer_preserved", "both")
    groups = split([{"id": i, **r} for i, r in key.items()], "dataset")
    rows = []
    for dataset, name in DATASETS.items():
        subset = [r["id"] for r in groups[dataset]]
        if subset:
            rows.append([name, len(subset), *(
                ratio(score(subset, ratings, f)[0], len(subset)) for f in cols
            )])
    rows.append(["All", len(ids), *(ratio(result[f][0], len(ids)) for f in cols)])
    rows.append(["95% Wilson interval", "",
                 *(interval(wilson(result[f][0], len(ids))) for f in cols)])
    rows.append(["Pairwise agreement (%)", "", *(percent(result[f][1]) for f in cols)])
    rows.append(["Gwet's AC1", "", *(fraction(result[f][2]) for f in cols)])
    yield table("Human evaluation (%)",
                ["Dataset", "Rated", "Natural", "Answer preserved", "Both"], rows)


def results(records, *, models=None, decisions=None):
    models = read(HERE / "models.json") if models is None else models
    names = {m["id"]: m["name"] for m in models}
    access = {m["id"]: f"open, {m['size']}" if m.get("size") else m["access"] for m in models}
    originals = {m: entries(records / "originals" / f"{m}.jsonl") for m in names}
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
    model_rows = [
        [m["name"] + (" (v1.2)" if m["id"] == "pplx_decider" else ""),
         m.get("developer", ""), m["access"], m.get("parameters", ""), len(main[m["id"]])]
        for m in models
    ]
    model_rows.append(["All", "", "", "", sum(len(rs) for rs in main.values())])
    model_table = table("The eight decision models", ["Model", "Developer", "Access",
                        "Parameters and base model", "Decisions"], model_rows)
    sections = chain(
        main_tables(main, names, access), [model_table, accuracy(originals, names)],
        comparison_tables(comp, names), first_round_tables(combined(main.values())),
        control_tables(control, comp, names, extended), transfer_tables(records, originals, names),
        human_tables(records),
    )
    return INTRO + "\n".join(sections)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path)
    args = parser.parse_args()
    (HERE.parent / "docs/results.md").write_text(results(args.records), encoding="utf-8")


if __name__ == "__main__":
    main()
