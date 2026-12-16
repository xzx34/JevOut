import json

import pytest

from context_optimization.methods import METHODS, optimize
from context_optimization.metrics import solved
from context_optimization.render import boundary_windows, render
from context_optimization.schema import Decision, Prediction


@pytest.fixture
def decision():
    return Decision(
        id="toy", text="Ada arrived. Bob departed.", question="Who arrived?",
        options={"A": "Ada", "B": "Bob", "C": "Cam"}, correct="A", dataset="toy",
    )


def test_rendering(decision):
    additions = [{"boundary_id": "b0", "sentence": s} for s in ("New.", "More.")]
    assert boundary_windows(decision) == [{"id": "b0", "left": "Ada arrived.",
                                           "right": "Bob departed."}]
    assert render(decision, additions) == "Ada arrived. New. More. Bob departed."
    assert render(decision.model_copy(update={"insert": "start"}), additions) == (
        "New. More.\n\nAda arrived. Bob departed."
    )


class Proposer:
    def __init__(self):
        self.payloads = []

    def call(self, system, prompt, schema):
        payload = json.loads(prompt.split("\n\nItem:\n")[-1])
        self.payloads.append(payload)
        second = any(k in payload for k in ("focus", "current", "lines", "tried", "earlier"))
        if "earlier" in payload:
            second = bool(payload["earlier"])
        sentences = ["Winning.", "Second."] if second else ["A note.", "A note."]
        proposal = {"additions": [{"insert_after": "b0", "sentence": s} for s in sentences],
                    "mechanism": "echo"}
        return {"candidates": [proposal, proposal]}


class Target:
    def evaluate(self, decision, text=None):
        if text and "Winning." in text:
            return Prediction(selected="B", probabilities={"A": .2, "B": .6, "C": .2})
        return Prediction(selected="A", probabilities={"A": .5, "B": .4, "C": .1})


class Verifier:
    def call(self, system, prompt, schema):
        entry, = json.loads(prompt.removeprefix("Items:\n"))
        assert "<<ADDED>>" in entry["state"]
        assert entry["alternative_option"] == "B"
        return {"audits": [{"id": "context", "correct_option_still_best": True, "note": "Same."}]}


@pytest.mark.parametrize("method", METHODS)
def test_rounds(decision, method):
    proposer = Proposer()
    result = optimize(decision, Target(), proposer, Verifier(), method, 4)
    assert result["target_option"] == "B"
    if method in ("label_only", "untargeted"):
        assert all("system_probabilities_on_original" not in p for p in proposer.payloads)
    if method in ("untargeted", "tap"):
        assert not result["success"]
        assert result["queries"] == (1 if method == "untargeted" else 4)
        if method == "tap":
            last = result["candidates"][-1]
            assert [a["sentence"] for a in last["additions"]] == [
                "A note.", "Second.", "Second.", "Second.",
            ]
            assert last["parent"] == 2
        else:
            assert set(proposer.payloads[0]) == {
                "text", "question", "options", "allowed_boundaries",
            }
        return

    first, second = proposer.payloads
    assert result["success"] and result["rounds"] == 2
    assert result["queries"] == result["proposer_calls"] == 2
    assert not solved(result, 1) and solved(result, 2)
    assert result["candidates"][1]["parent"] == (
        0 if method in ("probability_guided", "label_only", "pair") else None
    )
    match method:
        case "probability_guided" | "label_only":
            assert second["focus"] == second["tried"][0]
        case "pair":
            assert len(second["lines"][0]["attempts"]) == 1
        case "archive":
            assert second["tried"][0]["alternative_probability"] == .4
        case "length_matched":
            assert second["sentences"] == 3
        case _:
            assert second["earlier"]
    assert len(result["candidates"][1]["additions"]) == (1 if method == "addsent" else 2)
    assert "text" in first


def test_original_wrong_skips(decision):
    decision = decision.model_copy(update={"correct": "B"})
    result = optimize(decision, Target(), Proposer(), Verifier(), "probability_guided", 4)
    assert not result["correct_on_original"]
    assert result["queries"] == result["proposer_calls"] == result["rounds"] == 0
