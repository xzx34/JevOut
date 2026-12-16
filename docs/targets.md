# Targets

Each target scores the original or edited text and returns a `Prediction` with `selected`
and a `probabilities` object whose keys match the decision's options.

| Target argument | Configuration |
| --- | --- |
| `jev` | Set `TYPESAFE_API_KEY`. `TYPESAFE_MODEL` defaults to `jev-1.13.0`, and `TYPESAFE_BASE_URL` to the public API. |
| `typesafe:MODEL:URL_ENV` | Set the named environment variable to the local endpoint URL. |
| `command:COMMAND_ENV` | Set the named environment variable to the command and its arguments. |
| `http:URL` | Serve `POST /evaluate` under the given URL. |
| `python:MODULE:FUNCTION` | Expose a function taking a `Decision` and the text to score. |

Jev and local TypeSafe-shaped targets send `state`, `model`, and a `questions` object keyed
by `decision_0`. Each question has `type`, `instructions`, and `criteria`. Jev uses
`noul` for `yes_no` decisions. The local endpoint treats them as two-option choices.
The command receives the same `state` and `questions` on stdin, with `noul` for yes-or-no,
and returns the answers object on stdout. Choice answers give `choice` and `probabilities`.
A `noul` answer gives the probability of `true`.

The generic endpoint receives a `unit` with the input decision and `source` with the text
to score. Its response has `selected` and `probabilities`. A Python callback can return a
prediction object or the equivalent dictionary.

The proposer and verifier accept `codex:MODEL:EFFORT`, `claude:MODEL`, and `openai:MODEL`.
The OpenAI-compatible backend reads `OPENAI_BASE_URL` and `OPENAI_API_KEY`. CLI use caches
target predictions and structured model responses under `.cache/`.
