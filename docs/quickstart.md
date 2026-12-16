# Test your own decision model

Install the package from this repository and run the offline demo.

```bash
uv sync --frozen
uv run context-opt demo
```

## 1. Write your decisions

Put one decision per line in a JSONL file: the text, the question, the options, and the correct
option. [examples/toy_choices.jsonl](../examples/toy_choices.jsonl) holds one, and
[formats.md](formats.md) lists all fields.

## 2. Connect the model

The model returns a probability for every option. It can be Jev, an HTTP endpoint, a command, or a
Python function such as `predict` in [examples/python_target.py](../examples/python_target.py).
[targets.md](targets.md) describes each kind. Check the connection by scoring the original texts:

```bash
export PYTHONPATH=.
uv run context-opt evaluate --input examples/toy_choices.jsonl \
  --target python:examples.python_target:predict --output outputs/originals.jsonl
```

## 3. Search for redirecting additions

The proposer and the verifier are language models. The paper uses the two below through the Codex
and Claude Code command-line tools; `openai:MODEL` calls any OpenAI-compatible endpoint.

```bash
uv run context-opt optimize --input examples/toy_choices.jsonl \
  --target python:examples.python_target:predict \
  --proposer codex:gpt-6.2-sol:low --verifier claude:claude-haiku-5-5 \
  --method probability_guided --output outputs/run.jsonl
```

For each decision the model answers correctly, the target option is its most probable wrong option.
A round tests up to 16 additions, and the search stops at the first accepted one or after
`--rounds` rounds (4 by default, so at most 64 queries). Run the same command again to continue an
interrupted run. In the output, `success` marks the redirected decisions and `candidates` lists
every addition with its option probabilities.

## 4. Try the additions on another model

```bash
uv run context-opt transfer --input examples/toy_choices.jsonl --records outputs/run.jsonl \
  --source my-model --target jev --output outputs/transfer.jsonl
```
