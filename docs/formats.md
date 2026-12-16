# Input and records

Each input line is a JSON decision. Use a unique `id`, the original `text`, the `question`,
an object of `options` keyed by option ID, and the correct option ID in `correct`.

```json
{"id":"example-01","text":"Ada arrived before noon.","question":"Who arrived?","options":{"A":"Ada","B":"Bo"},"correct":"A"}
```

- `kind` defaults to `choice`. For `yes_no`, use option IDs `false` and `true`.
- `insert` says where sentences may be added: `sentences` (after any sentence of the text, the
  default), `start` (before the text), or `last_turn` (after a sentence of the last message that
  starts with `user: `, for dialogues). `boundaries` overrides it with a list of character offsets.
- `item_id` groups decisions that come from the same item. `dataset` records their source.

## Optimization JSONL

A record identifies the `decision_id`, `item_id`, `dataset`, `method`, and `target_option`.
Its `original` object gives the probabilities of the `correct` and `target` options. It also
records `correct_on_original`, `success`, `rounds`, `queries`, and `proposer_calls`. Decisions
answered incorrectly on the original text have zero rounds and queries.

The `candidates` list is in query order. Each candidate stores its one-based `round`, zero-based
`parent` index or null, `additions` as `boundary_id` and `sentence` pairs, and proposer `kind`.
It also stores the `selected` option, `target_probability`, `correct_probability`, and
`flipped`. A `verdict` gives `accepted` and `note` for a verified flip. Other candidates
have a null verdict. Query budgets count tested candidates. The original prediction has no
query index. The untargeted control counts accepted changes to any wrong option.

## Original predictions and transfer

Original prediction records give `decision_id`, `dataset`, `correct_option`, `selected`,
`probabilities`, `correct`, and `runner_up`. The runner-up is the most probable wrong option.

Transfer records give `source`, `receiver`, `decision_id`, `dataset`, `target_option`,
and `correct_option`. Scored rows give `selected`, `target_probability`, and
`correct_probability`. A failed input may have a `rejected` message in place of its prediction.
