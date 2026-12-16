import argparse
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .demo import demo
from .io import append_jsonl, read_jsonl
from .llm import Backend
from .methods import METHODS, optimize, runner_up
from .metrics import first_accepted
from .render import render
from .schema import Decision
from .targets import CachedTarget, TargetRejected, make_target


def originals(target, decision):
    row = {"decision_id": decision.id, "dataset": decision.dataset,
           "correct_option": decision.correct}
    try:
        answer = target.evaluate(decision)
    except TargetRejected:
        return {**row, "selected": None, "probabilities": {}, "correct": False, "runner_up": None}
    return {**row, **answer.model_dump(), "correct": answer.selected == decision.correct,
            "runner_up": runner_up(decision, answer)}


def transfer(target, receiver, source, decision, record):
    result = first_accepted(record)
    option = record["target_option"]
    row = {"source": source, "receiver": receiver, "decision_id": decision.id,
           "dataset": decision.dataset, "target_option": option, "correct_option": decision.correct}
    try:
        prediction = target.evaluate(decision, render(decision, result[1]["additions"]))
    except TargetRejected as error:
        return {**row, "rejected": str(error)}
    return {**row, "selected": prediction.selected,
            "target_probability": prediction.probabilities[option],
            "correct_probability": prediction.probabilities[decision.correct]}


def pending(path):
    return {row["decision_id"] for row in read_jsonl(path)} if path.exists() else set()


def process(output, jobs, work, workers):
    failed = False
    with ThreadPoolExecutor(workers) as pool:
        futures = [pool.submit(work, job) for job in jobs]
        for future in as_completed(futures):
            try:
                row = future.result()
                if row is not None:
                    append_jsonl(output, row)
            except Exception as error:
                failed = True
                print(f"{error!r}", file=sys.stderr)
    return int(failed)


def main():
    parser = argparse.ArgumentParser(prog="context-opt")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo")
    for name in ("evaluate", "optimize", "transfer"):
        sub = commands.add_parser(name)
        sub.add_argument("--input", type=Path, required=True)
        sub.add_argument("--target", required=True)
        sub.add_argument("--output", type=Path, required=True)
        sub.add_argument("--workers", type=int, default=8)
        if name == "optimize":
            sub.add_argument("--proposer", required=True)
            sub.add_argument("--verifier", required=True)
            sub.add_argument("--method", choices=METHODS, required=True)
            sub.add_argument("--rounds", type=int, default=4)
        elif name == "transfer":
            sub.add_argument("--records", type=Path, required=True)
            sub.add_argument("--source", required=True)
    args = parser.parse_args()
    if args.command == "demo":
        demo()
        return
    target = CachedTarget(make_target(args.target), ".cache")
    decisions = {r["id"]: Decision.model_validate(r) for r in read_jsonl(args.input)}
    done = pending(args.output)
    if args.command == "evaluate":
        return process(args.output, (d for d in decisions.values() if d.id not in done),
                       lambda d: originals(target, d), args.workers)
    if args.command == "optimize":
        proposer, verifier = Backend(args.proposer), Backend(args.verifier)
        return process(
            args.output, (d for d in decisions.values() if d.id not in done),
            lambda d: optimize(d, target, proposer, verifier, args.method, args.rounds),
            args.workers,
        )
    jobs = (r for r in read_jsonl(args.records)
            if r["decision_id"] not in done and first_accepted(r))

    def transfer_one(record):
        decision = decisions[record["decision_id"]]
        if originals(target, decision)["correct"]:
            return transfer(target, args.target, args.source, decision, record)
        return None

    return process(args.output, jobs, transfer_one, args.workers)
