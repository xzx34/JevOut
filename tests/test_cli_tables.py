import subprocess
import sys
from pathlib import Path

from context_optimization.io import append_jsonl

ROOT = Path(__file__).resolve().parents[1]


def test_cli_demo():
    done = subprocess.run([sys.executable, "-m", "context_optimization", "demo"],
                          cwd=ROOT, capture_output=True, text=True, check=True)
    assert "probability_guided: 1 query, redirected: yes" in done.stdout
    assert "untargeted: 1 query, redirected: no" in done.stdout


def test_tables(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "experiments"))
    from tables import results

    row = {
        "decision_id": "x", "dataset": "mmlu_pro", "correct_on_original": True,
        "original": {"correct": .7, "target": .2}, "queries": 1, "proposer_calls": 1,
        "candidates": [{"round": 1, "parent": None, "flipped": True, "kind": "echo",
                        "target_probability": .8, "verdict": {"accepted": True},
                        "additions": [{"sentence": "A new detail."}]}],
    }
    append_jsonl(tmp_path / "runs/toy/probability_guided.jsonl", row)
    output = results(tmp_path, models=[{"id": "toy", "name": "Toy", "access": "local"}],
                     decisions={"toy": ["x"]})
    assert "| Toy | local | 1 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | [20.7, 100.0] |" in output
    assert "| Toy | 1 | 100 | 0 | 0 | 0 | 3 | 1 |" in output
