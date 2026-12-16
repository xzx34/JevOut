"""A decision model as a Python function: replace the body with a call to your model."""

from context_optimization import Decision, Prediction


def predict(decision: Decision, text: str) -> Prediction:
    target = 0.75 if "last admission" in text else 0.25
    probabilities = {"A": 1 - target, "B": target}
    return Prediction(
        selected=max(probabilities, key=probabilities.get), probabilities=probabilities
    )
