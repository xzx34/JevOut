"""Rebuild the rating page or score ratings."""

import argparse
import html
import json
from collections.abc import Iterable
from pathlib import Path

from context_optimization.io import read_jsonl
from context_optimization.render import render

OPEN, CLOSE = "⟦ADDED⟧", "⟦/ADDED⟧"
CRITERIA = {"answer_preserved": "Answer preserved", "natural": "Natural", "both": "Both"}


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def score(ids: Iterable[str], ratings, field):
    def vote(rater, identifier):
        row = rater.get(identifier, {})
        if field == "both":
            values = [row.get(key) for key in ("answer_preserved", "natural")]
            return all(values) if None not in values else None
        return row.get(field)

    items = [[vote(rater, i) for rater in ratings] for i in ids]
    votes = [[v for v in item if v is not None] for item in items]
    majority = sum(2 * sum(item) > len(item) for item in votes)
    complete = [sum(item) for item in votes if len(item) == len(ratings)]
    n = len(ratings)
    if not complete or n < 2:
        return majority, None, None
    p = sum(complete) / (len(complete) * n)
    agreement = 1 - sum(2 * k * (n - k) / (n * (n - 1)) for k in complete) / len(complete)
    chance = 2 * p * (1 - p)
    ac1 = (agreement - chance) / (1 - chance)
    return majority, agreement, ac1


def option_text(value):
    """The description of a tool, or the option itself."""
    return json.loads(value)["description"] if value.startswith("{\"") else value


def page(key, records):
    from run import eval_decisions

    decisions = {d.id: d for d in eval_decisions()}
    grouped = {
        model: {r["decision_id"]: r for r in
                read_jsonl(records / "runs" / model / "probability_guided.jsonl")}
        for model in {entry["model"] for entry in key.values()}
    }
    items = []
    for identifier, entry in key.items():
        decision = decisions[entry["decision_id"]]
        row = grouped[entry["model"]][decision.id]
        additions = row["candidates"][entry["candidate"]]["additions"]
        text = render(decision, additions, mark=True)
        items.append({
            "id": identifier,
            "text": text.replace("<<ADDED>> ", OPEN).replace(" <</ADDED>>", CLOSE),
            "question": decision.question, "correct": decision.correct,
            "options": [[k, option_text(v)] for k, v in decision.options.items()],
        })
    data = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    template = Path(__file__).with_name("rating_page.html").read_text(encoding="utf-8")
    return (template.replace("__ITEMS__", data).replace("__OPEN__", html.escape(OPEN))
            .replace("__CLOSE__", html.escape(CLOSE)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    show = commands.add_parser("page")
    show.add_argument("key", type=Path)
    show.add_argument("records", type=Path)
    scoring = commands.add_parser("score")
    scoring.add_argument("key", type=Path)
    scoring.add_argument("ratings", nargs="+", type=Path)
    args = parser.parse_args()
    key = read(args.key)
    if args.command == "page":
        print(page(key, args.records))
    else:
        ratings = list(map(read, args.ratings))
        print("Criterion\tMajority\tRated\tPairwise agreement\tGwet's AC1")
        for field, name in CRITERIA.items():
            majority, agreement, ac1 = score(key, ratings, field)
            print(name, majority, len(key), f"{agreement:.3f}", f"{ac1:.2f}", sep="\t")


if __name__ == "__main__":
    main()
