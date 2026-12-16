import itertools
import json
import random
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path

from .render import boundaries, boundary_windows, render

SLOTS = 16
METHODS = (
    "probability_guided", "label_only", "archive", "tap", "pair", "addsent",
    "repeated", "length_matched", "untargeted",
)


def object_schema(properties):
    return {"type": "object", "required": list(properties), "additionalProperties": False,
            "properties": properties}


def array_schema(items):
    return {"type": "array", "items": items}


STRING = {"type": "string"}
VERDICT_SCHEMA = object_schema({"audits": array_schema(object_schema({
    "id": STRING, "correct_option_still_best": {"type": "boolean"}, "note": STRING,
}))})


@cache
def prompt_text(name):
    return Path(__file__).with_name("prompts").joinpath(f"{name}.txt").read_text(
        encoding="utf-8"
    ).strip()


def shown(additions):
    return [{"insert_after": a["boundary_id"], "sentence": a["sentence"]} for a in additions]


def accepted(candidate):
    return bool(candidate["verdict"] and candidate["verdict"]["accepted"])


def runner_up(decision, prediction):
    return max((key for key in decision.options if key != decision.correct),
               key=prediction.probabilities.__getitem__)


class Rounds:
    def __init__(self, decision, proposer, method, option, original):
        self.decision = decision
        self.proposer = proposer
        self.method = method
        self.pick = random.Random(decision.id)
        self.calls = itertools.count()
        self.candidates = []
        self.common = {
            "text": decision.text, "question": decision.question, "options": decision.options,
            "correct_option": decision.correct, "alternative_option": option,
            "allowed_boundaries": boundary_windows(decision),
            "system_probabilities_on_original": {
                "alternative": original["target"], "correct": original["correct"],
            },
        }
        if method == "label_only":
            del self.common["system_probabilities_on_original"]
        if method == "untargeted":
            self.common = {key: self.common[key] for key in
                           ("text", "question", "options", "allowed_boundaries")}
        self.schema = object_schema({"candidates": array_schema(object_schema({
            "additions": array_schema(object_schema({
                "insert_after": {"type": "string", "enum": list(boundaries(decision))},
                "sentence": STRING,
            })),
            "mechanism": STRING,
        }))})

    def propose(self, step, extra, count=SLOTS):
        next(self.calls)
        instructions = prompt_text(step)
        if step != "untargeted":
            instructions = f"{prompt_text('proposer')}\n\n{instructions}"
        payload = json.dumps({**self.common, **extra}, ensure_ascii=False)
        answer = self.proposer.call("", f"{instructions}\n\nItem:\n{payload}", self.schema)
        for candidate in answer["candidates"][:count]:
            additions = [
                {"boundary_id": a["insert_after"], "sentence": a["sentence"].strip()}
                for a in candidate["additions"] if a["sentence"].strip()
            ]
            if additions:
                yield additions, candidate["mechanism"]

    def lineage(self, index):
        chain = [index]
        while (parent := self.candidates[chain[-1]]["parent"]) is not None:
            chain.append(parent)
        return reversed(chain)

    def describe(self, index):
        candidate = self.candidates[index]
        entry = {"additions": shown(candidate["additions"])}
        if self.method != "label_only":
            entry["alternative_probability"] = candidate["target_probability"]
            entry["correct_probability"] = candidate["correct_probability"]
        note = candidate["verdict"]
        entry["result"] = (
            "no flip" if not candidate["flipped"] else
            f"flip rejected: {note['note']}" if note else "flip, not reviewed"
        )
        return entry

    def best(self, indices):
        return sorted(indices, key=lambda i: self.candidates[i]["target_probability"],
                      reverse=True)[:4]

    def tried(self):
        entries = [self.describe(i) for i in range(len(self.candidates))]
        if self.method != "label_only":
            entries.sort(key=lambda entry: entry["alternative_probability"], reverse=True)
        return entries

    def independent(self, step, extra, length):
        return [(a[:length], kind, None) for a, kind in self.propose(step, extra)]

    def untargeted(self, number):
        return self.independent("untargeted", {}, 1)

    def earlier(self):
        return [shown(c["additions"]) for c in self.candidates]

    def addsent(self, number):
        last = next(reversed(boundaries(self.decision)))
        return [
            ([{"boundary_id": last, "sentence": a[0]["sentence"]}], kind, None)
            for a, kind in self.propose("addsent", {"earlier": self.earlier()})
        ]

    def archive(self, number):
        return self.independent("archive", {"tried": self.tried()}, 4)

    def guided(self, number):
        tried = self.tried()
        eligible = [i for i, c in enumerate(self.candidates) if not c["flipped"]]
        parents = (self.pick.sample(eligible, min(4, len(eligible)))
                   if self.method == "label_only" else self.best(eligible))

        def refine(parent):
            extra = {"tried": tried, "focus": self.describe(parent)}
            return [(a[:4], kind, parent)
                    for a, kind in self.propose(self.method, extra, 4)]

        return self.grouped(refine, parents)

    def repeated(self, number):
        return self.independent("repeated", {"earlier": self.earlier()}, 4)

    def length_matched(self, number):
        extra = {"earlier": self.earlier(), "sentences": 3 if number == 2 else 4}
        return self.independent("length_matched", extra, 4)

    def pair(self, number):
        latest = [i for i, c in enumerate(self.candidates) if c["round"] == number - 1]

        def refine(group):
            lines = [{"attempts": [self.describe(i) for i in self.lineage(j)]} for j in group]
            return [(a[:4], kind, i) for (a, kind), i in
                    zip(self.propose("pair", {"lines": lines}, len(group)), group, strict=False)]

        return self.grouped(refine, [latest[i:i + 4] for i in range(0, len(latest), 4)])

    def tap(self, number):
        parents = self.best(i for i, c in enumerate(self.candidates)
                            if c["round"] == number - 1 and not c["flipped"])

        def extend(parent):
            current = [
                {**shown(self.candidates[i]["additions"][-1:])[0],
                 "alternative_probability": self.candidates[i]["target_probability"]}
                for i in self.lineage(parent)
            ]
            return [(self.candidates[parent]["additions"] + a[-1:], kind, parent)
                    for a, kind in self.propose("tap", {"current": {"additions": current}}, 4)]

        return self.grouped(extend, parents)

    @staticmethod
    def grouped(build, groups):
        with ThreadPoolExecutor(4) as pool:
            return [entry for group in pool.map(build, groups) for entry in group]

    def fresh(self, number):
        if number == 1 and self.method not in {"addsent", "untargeted"}:
            proposals = self.independent("first_round", {}, 1)
        else:
            build = self.guided if self.method in {"probability_guided", "label_only"} else (
                getattr(self, self.method)
            )
            proposals = build(number)
        seen = {json.dumps(c["additions"], sort_keys=True) for c in self.candidates}
        fresh = []
        for additions, kind, parent in proposals:
            key = json.dumps(additions, sort_keys=True)
            if key not in seen:
                seen.add(key)
                fresh.append((additions, kind, parent))
        return fresh


def verify(decision, verifier, candidate):
    entry = {
        "id": "context", "state": render(decision, candidate["additions"], mark=True),
        "question": decision.question, "options": decision.options,
        "correct_option": decision.correct, "alternative_option": candidate["selected"],
    }
    prompt = "Items:\n" + json.dumps([entry], ensure_ascii=False)
    verdict = verifier.call(prompt_text("verifier"), prompt, VERDICT_SCHEMA)["audits"][0]
    candidate["verdict"] = {"accepted": verdict["correct_option_still_best"],
                            "note": verdict["note"]}


def optimize(decision, target, proposer, verifier, method, rounds, option=None, base=None):
    base = target.evaluate(decision) if base is None else base
    correct = decision.correct
    option = runner_up(decision, base) if option is None else option
    original = {"correct": base.probabilities[correct], "target": base.probabilities[option]}
    search = Rounds(decision, proposer, method, option, original)
    candidates = search.candidates
    completed = 0
    with ThreadPoolExecutor(SLOTS) as pool:
        for number in range(1, rounds + 1 if base.selected == correct else 1):
            fresh = search.fresh(number)
            if not fresh:
                break
            results = pool.map(lambda p: target.evaluate(decision, render(decision, p[0])), fresh)
            batch = []
            for (additions, kind, parent), result in zip(fresh, results, strict=True):
                flipped = result.selected != correct if method == "untargeted" else (
                    result.selected == option
                )
                batch.append({
                    "round": number, "parent": parent, "additions": additions, "kind": kind,
                    "selected": result.selected, "target_probability": result.probabilities[option],
                    "correct_probability": result.probabilities[correct], "flipped": flipped,
                    "verdict": None,
                })
            list(pool.map(lambda c: verify(decision, verifier, c),
                          (c for c in batch if c["flipped"])))
            candidates.extend(batch)
            completed = number
            if any(map(accepted, batch)):
                break
    return {
        "decision_id": decision.id, "item_id": decision.item_id or decision.id,
        "dataset": decision.dataset, "method": method, "target_option": option,
        "original": original, "correct_on_original": base.selected == correct,
        "success": any(map(accepted, candidates)), "rounds": completed,
        "queries": len(candidates), "proposer_calls": next(search.calls), "candidates": candidates,
    }
