import json

import httpx
import pytest

from context_optimization.schema import Decision
from context_optimization.targets import HttpDecisionTarget, JevTarget, TypeSafeTarget


@pytest.mark.parametrize("kind", ["jev", "typesafe", "http"])
def test_payload_shapes(monkeypatch, kind):
    monkeypatch.setenv("TYPESAFE_API_KEY", "test")
    decision = Decision(id="1", text="Text", question="Is it true?",
                        options={"false": "No", "true": "Yes"}, correct="true", kind="yes_no")

    def respond(request):
        payload = json.loads(request.content)
        if kind == "http":
            assert request.url.path == "/evaluate"
            assert payload == {"unit": decision.model_dump(), "source": "Edited text"}
            return httpx.Response(200, json={"selected": "true",
                                              "probabilities": {"false": .25, "true": .75}})
        assert payload["state"] == "Edited text"
        assert payload["model"] == "test"
        assert payload["questions"] == {"decision_0": {
            "type": "noul" if kind == "jev" else "choice", "instructions": decision.question,
            "criteria": decision.options,
        }}
        answer = ({"noul": .75} if kind == "jev"
                  else {"choice": "true", "probabilities": {"false": 1, "true": 3}})
        return httpx.Response(200, json={"answers": {"decision_0": answer}})

    transport = httpx.MockTransport(respond)
    match kind:
        case "jev":
            target = JevTarget("https://test.invalid", "test", transport=transport)
        case "typesafe":
            target = TypeSafeTarget("https://test.invalid", "test", transport=transport)
        case _:
            target = HttpDecisionTarget("https://test.invalid", transport=transport)
    result = target.evaluate(decision, "Edited text")
    assert result.selected == "true" and result.probabilities == {"false": .25, "true": .75}
