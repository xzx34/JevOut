# Reproduce the experiments

From the repository root, install the dataset dependency and build the pinned decisions.

```bash
uv sync --extra data
uv run python experiments/build_data.py
```

The builder downloads the revisions in [sources.json](sources.json), checks every item against
`manifests/`, and writes the decisions to `data/`. The benchmark texts keep their own licenses.
SATA expands each item into one yes-or-no decision per candidate answer.

The manifests list the 100 evaluation and 50 development items of each dataset in the order in
which they were drawn. Within each category, items are ordered by the SHA-256 of `SEED:ITEM_ID`;
the categories are ordered by the SHA-256 of `SEED:CATEGORY` and give one item each in turn.
The seed is 20260921, and 20260922 for development items drawn from the same pool as the evaluation
items. MMLU-Pro and LAR-ECHR take the development items from the validation split and the evaluation
items from the test split. The category is the subject (MMLU-Pro), the field (SuperGPQA), the task
(MuSR, ToMBench), and the combination of category, number of options, and number of correct options
(SATA). SuperGPQA questions that also occur in MMLU-Pro, repeated ToMBench stories, and repeated
BFCL checkpoints are removed first.

Configure the endpoint or command environment variables in [models.json](models.json)
and authenticate the Codex and Claude Code CLIs. Use any model ID listed in that file.

```bash
uv run python experiments/run.py originals jev
uv run python experiments/run.py optimize jev probability_guided
uv run python experiments/run.py optimize jev label_only
uv run python experiments/run.py optimize jev probability_guided --rounds 8
uv run python experiments/run.py transfer jev
```

The main run uses the full registered decision list. Comparison methods use the registered
comparison decisions. Use eight rounds for the Jev 128-query comparison. The untargeted
control defaults to one round. To evaluate transfer to a receiving model, generate its
original predictions and the main runs for the other seven models first. Commands write
records under `records/` and continue from existing rows.

## Recompute the tables

Extract `jevout-records-v0.3.0.zip` and pass the extracted records directory to the table script.

```bash
uv run python experiments/tables.py path/to/jevout-records
```

This writes [docs/results.md](../docs/results.md), including the scores of the human evaluation.
[human_eval.py](human_eval.py) holds the scorer and builds the page on which the raters worked
from [rating_page.html](rating_page.html).
