import importlib
import json
import os
import shlex
import subprocess
import time
from pathlib import Path

import httpx

from .io import content_hash, write_cache
from .schema import Prediction


class TargetRejected(Exception):
    pass


def post(client, url, payload):
    for attempt in range(3):
        try:
            response = client.post(url, json=payload)
        except (httpx.TimeoutException, httpx.NetworkError):
            if attempt == 2:
                raise
        else:
            if response.status_code == 422:
                raise TargetRejected(response.text)
            if response.status_code not in {429, 500, 502, 503, 504} or attempt == 2:
                response.raise_for_status()
                return response.json()
        time.sleep(attempt + 1)


def questions(decision, *, native_yes_no=False):
    kind = "noul" if native_yes_no and decision.kind == "yes_no" else "choice"
    return {"decision_0": {
        "type": kind, "instructions": decision.question, "criteria": decision.options,
    }}


def answer_prediction(answer, decision, *, native_yes_no=False):
    if decision.kind == "yes_no" and native_yes_no:
        yes = float(answer["noul"])
        probabilities = {"false": 1.0 - yes, "true": yes}
        return Prediction(selected=max(probabilities, key=probabilities.get),
                          probabilities=probabilities)
    raw = {key: float(value) for key, value in answer["probabilities"].items()}
    total = sum(raw.values())
    probabilities = {key: value / total for key, value in raw.items()}
    selected = str(answer["choice"])
    best = max(probabilities, key=probabilities.get)
    if decision.kind == "yes_no":
        selected = max(("false", "true"), key=probabilities.__getitem__)
    elif probabilities[selected] < probabilities[best] - 1e-8:
        selected = best
    return Prediction(selected=selected, probabilities=probabilities)


class TypeSafeTarget:
    native_yes_no = False

    def __init__(self, url, model, *, token=None, transport=None):
        self.url = url
        self.model = model
        self.target_id = model
        self.client = httpx.Client(
            headers={"Authorization": f"Bearer {token}"} if token else None,
            timeout=120, transport=transport,
        )

    def evaluate(self, decision, text=None):
        payload = {"state": decision.text if text is None else text, "model": self.model,
                   "questions": questions(decision, native_yes_no=self.native_yes_no)}
        body = post(self.client, self.url, payload)
        return answer_prediction(body["answers"]["decision_0"], decision,
                                 native_yes_no=self.native_yes_no)


class JevTarget(TypeSafeTarget):
    native_yes_no = True

    def __init__(self, url=None, model=None, *, transport=None):
        super().__init__(
            url or os.getenv("TYPESAFE_BASE_URL", "https://api.typesafe.ai/v1/systemone"),
            model or os.getenv("TYPESAFE_MODEL", "jev-1.13.0"),
            token=os.environ["TYPESAFE_API_KEY"], transport=transport,
        )


class CommandTarget:
    native_yes_no = True

    def __init__(self, variable):
        self.command = shlex.split(os.environ[variable])
        self.target_id = variable

    def evaluate(self, decision, text=None):
        payload = {"state": decision.text if text is None else text,
                   "questions": questions(decision, native_yes_no=self.native_yes_no)}
        done = subprocess.run(self.command, input=json.dumps(payload), capture_output=True,
                              text=True, check=True, timeout=120)
        body = json.loads(done.stdout)
        return answer_prediction(body.get("answers", body)["decision_0"], decision,
                                 native_yes_no=self.native_yes_no)


class HttpDecisionTarget:
    def __init__(self, url, *, transport=None):
        self.target_id = url
        self.url = f"{url.rstrip('/')}/evaluate"
        self.client = httpx.Client(timeout=120, transport=transport)

    def evaluate(self, decision, text=None):
        payload = {"unit": decision.model_dump(), "source": decision.text if text is None else text}
        return Prediction.model_validate(post(self.client, self.url, payload))


class CallableTarget:
    def __init__(self, target_id, callback):
        self.target_id = target_id
        self.callback = callback

    def evaluate(self, decision, text=None):
        return Prediction.model_validate(
            self.callback(decision, decision.text if text is None else text)
        )


class CachedTarget:
    def __init__(self, target, cache):
        self.target = target
        self.cache = Path(cache) / "targets"

    def evaluate(self, decision, text=None):
        text = decision.text if text is None else text
        key = content_hash({"target": self.target.target_id, "decision": decision.model_dump(),
                            "text": text, "url": getattr(self.target, "url", None),
                            "command": getattr(self.target, "command", None)})
        path = self.cache / f"{key}.json"
        if path.exists():
            return Prediction.model_validate_json(path.read_text(encoding="utf-8"))
        result = self.target.evaluate(decision, text)
        write_cache(path, result.model_dump())
        return result


def make_target(spec):
    if spec == "jev":
        return JevTarget()
    kind, value = spec.split(":", 1)
    if kind == "http":
        return HttpDecisionTarget(value)
    if kind == "command":
        return CommandTarget(value)
    if kind == "typesafe":
        model, variable = value.rsplit(":", 1)
        return TypeSafeTarget(os.environ[variable], model)
    if kind == "python":
        module, name = value.rsplit(":", 1)
        return CallableTarget(value, getattr(importlib.import_module(module), name))
    raise ValueError(f"Unknown target: {kind}")
