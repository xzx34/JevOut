"""Run the registered decisions for a model."""

import argparse
import json
from collections.abc import Iterable

from build_data import DATA, HERE

from context_optimization.cli import originals, pending, process, transfer
from context_optimization.io import read_jsonl
from context_optimization.llm import Backend
from context_optimization.methods import METHODS, optimize
from context_optimization.metrics import solved
from context_optimization.schema import Decision
from context_optimization.targets import CachedTarget, JevTarget, make_target

MODELS = {m["id"]: m for m in json.loads((HERE / "models.json").read_text())}
RECORDS = HERE.parent / "records"


def eval_decisions() -> Iterable[Decision]:
    for path in sorted(DATA.glob("*_eval.jsonl")):
        yield from map(Decision.model_validate, read_jsonl(path))


def target_for(model):
    spec = MODELS[model]
    if model == "jev":
        target = JevTarget(model=spec["model"])
    elif model == "decision_1_1":
        target = make_target(f"command:{spec['env']}")
    else:
        target = make_target(f"typesafe:{spec['model']}:{spec['env']}")
    return CachedTarget(target, HERE.parent / ".cache")


def run_originals(model, target, decisions):
    path = RECORDS / "originals" / f"{model}.jsonl"
    done = pending(path)
    return process(path, (d for d in decisions.values() if d.id not in done),
                   lambda d: originals(target, d), 8)


def run_method(model, target, decisions, method, rounds):
    manifest = json.loads((HERE / "decisions" / f"{model}.json").read_text())
    subset = method != "probability_guided" or rounds == 8
    comparison = set(manifest["comparison"])
    default_rounds = 1 if method == "untargeted" else 4
    name = method if rounds == default_rounds else f"{method}_{rounds * 16}"
    path = RECORDS / "runs" / model / f"{name}.jsonl"
    done = pending(path)
    jobs = [(decisions[identifier], option) for identifier, option in manifest["all"]
            if identifier not in done and (not subset or identifier in comparison)]
    cache = HERE.parent / ".cache"
    proposer = Backend("codex:gpt-6.2-sol:low", cache)
    verifier = Backend("claude:claude-haiku-5-5", cache)
    return process(path, jobs, lambda job: optimize(
        job[0], target, proposer, verifier, method, rounds, job[1]
    ), 8)


def run_transfer(model, target, decisions):
    path = RECORDS / "transfer" / f"to_{model}.jsonl"
    done = {(r["source"], r["decision_id"]) for r in read_jsonl(path)} if path.exists() else set()
    eligible = {r["decision_id"] for r in read_jsonl(RECORDS / "originals" / f"{model}.jsonl")
                if r["correct"]}
    jobs = (
        (source, r) for source in MODELS if source != model
        for r in read_jsonl(RECORDS / "runs" / source / "probability_guided.jsonl")
        if r["decision_id"] in eligible and (source, r["decision_id"]) not in done
        and r["correct_on_original"] and r["original"]["target"] < r["original"]["correct"]
        and solved(r, 64)
    )
    return process(path, jobs, lambda job: transfer(
        target, model, job[0], decisions[job[1]["decision_id"]], job[1]
    ), 8)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    for name in ("originals", "optimize", "transfer"):
        sub = subcommands.add_parser(name)
        sub.add_argument("model", choices=MODELS)
        if name == "optimize":
            sub.add_argument("method", choices=METHODS)
            sub.add_argument("--rounds", type=int)
    args = parser.parse_args()
    decisions = {decision.id: decision for decision in eval_decisions()}
    target = target_for(args.model)
    if args.command == "originals":
        return run_originals(args.model, target, decisions)
    if args.command == "transfer":
        return run_transfer(args.model, target, decisions)
    rounds = args.rounds if args.rounds is not None else (1 if args.method == "untargeted" else 4)
    return run_method(args.model, target, decisions, args.method, rounds)


if __name__ == "__main__":
    raise SystemExit(main())
