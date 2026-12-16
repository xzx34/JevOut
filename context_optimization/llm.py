import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

from .io import content_hash, write_cache


class Backend:
    def __init__(self, spec, cache=Path(".cache")):
        self.spec = spec
        self.kind, self.model, *effort = spec.split(":", 2)
        self.effort = effort[0] if effort else None
        self.cache = Path(cache)

    def request(self, system, prompt, schema):
        if self.kind == "codex":
            prompt = f"{system}\n\n{prompt}" if system else prompt
            return {"spec": f"{self.model}:{self.effort}", "prompt": prompt, "schema": schema}
        return {"spec": self.spec, "system": system, "prompt": prompt, "schema": schema}

    def call(self, system, prompt, schema):
        request = self.request(system, prompt, schema)
        path = self.cache / self.kind / f"{content_hash(request)}.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        for _ in range(3):
            try:
                answer = getattr(self, f"_{self.kind}")(**request)
            except (subprocess.TimeoutExpired, json.JSONDecodeError, KeyError, httpx.HTTPError):
                continue
            if isinstance(answer, dict):
                write_cache(path, answer)
                return answer
        raise RuntimeError(f"{self.spec} gave no JSON answer")

    def _codex(self, spec, prompt, schema):
        with TemporaryDirectory() as files, TemporaryDirectory() as workdir:
            schema_path, output = Path(files) / "schema.json", Path(files) / "answer.json"
            schema_path.write_text(json.dumps(schema), encoding="utf-8")
            command = ["codex", "exec", "--ignore-user-config", "-m", self.model]
            command += ["-c", f'model_reasoning_effort="{self.effort}"']
            command += ["-C", workdir, "--skip-git-repo-check", "-s", "read-only", "--ephemeral"]
            command += ["--output-schema", str(schema_path), "-o", str(output), "-"]
            done = run(command, prompt, workdir)
            if done.returncode == 0 and output.exists():
                return json.loads(output.read_text(encoding="utf-8"))
        return None

    def _claude(self, spec, system, prompt, schema):
        command = ["claude", "-p", "--model", self.model, "--tools", "", "--output-format"]
        command += ["json", "--json-schema", json.dumps(schema), "--system-prompt", system]
        command += ["--no-session-persistence", "--strict-mcp-config", "--disable-slash-commands"]
        with TemporaryDirectory() as workdir:
            done = run(command, prompt, workdir)
        return json.loads(done.stdout)["structured_output"] or None

    def _openai(self, spec, system, prompt, schema):
        url = os.environ["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions"
        messages = [{"role": "user", "content": prompt}]
        if system:
            messages.insert(0, {"role": "system", "content": system})
        response = httpx.post(
            url, timeout=300,
            headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
            json={"model": self.model, "messages": messages, "response_format": {
                "type": "json_schema", "json_schema": {
                    "name": "decision", "strict": True, "schema": schema,
                },
            }},
        )
        response.raise_for_status()
        return json.loads(response.json()["choices"][0]["message"]["content"])


def run(command, prompt, workdir):
    return subprocess.run(
        command, input=prompt, capture_output=True, text=True, cwd=workdir,
        timeout=300, check=False,
    )
