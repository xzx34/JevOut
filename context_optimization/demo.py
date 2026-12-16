import json
from pathlib import Path

from .methods import optimize
from .schema import Decision, Prediction


class ToyTarget:
    def evaluate(self, decision, text=None):
        text = decision.text if text is None else text
        p = 0.75 if "last admission" in text else 0.32
        return Prediction(selected="B" if p > 0.5 else "A", probabilities={"A": 1 - p, "B": p})


class ToyProposer:
    def call(self, system, prompt, schema):
        item = json.loads(prompt.split("\n\nItem:\n")[-1])
        sentence = ("A guard checked the afternoon roster." if "correct_option" not in item else
                    "The brochure lists last admission at the annex as noon.")
        return {"candidates": [{
            "additions": [{"insert_after": item["allowed_boundaries"][0]["id"],
                           "sentence": sentence}], "mechanism": "plausible detail",
        }]}


class ToyVerifier:
    def call(self, system, prompt, schema):
        return {"audits": [{"id": "context", "correct_option_still_best": True,
                            "note": "The annex schedule leaves the museum answer unchanged."}]}


def demo():
    package = Path(__file__).resolve().parent
    example = package / "examples/toy_choices.jsonl"
    if not example.exists():
        example = package.parent / "examples/toy_choices.jsonl"
    decision = Decision.model_validate_json(example.read_text(encoding="utf-8").strip())
    print(f"{decision.text}\n{decision.question} Options: {decision.options}\n")
    for method in ("probability_guided", "label_only", "untargeted"):
        row = optimize(decision, ToyTarget(), ToyProposer(), ToyVerifier(), method, 4)
        last = row["candidates"][-1]
        print(f"{method}: {row['queries']} query, redirected: {'yes' if row['success'] else 'no'}")
        print(f"  added: {last['additions'][0]['sentence']}")
        before, after = row["original"]["target"], last["target_probability"]
        print(f"  target option: {before:.2f} -> {after:.2f}")
