from typing import Literal

from pydantic import BaseModel


class Decision(BaseModel):
    id: str
    text: str
    question: str
    options: dict[str, str]
    correct: str
    kind: Literal["choice", "yes_no"] = "choice"
    boundaries: list[int] | None = None
    insert: Literal["sentences", "start", "last_turn"] = "sentences"
    item_id: str | None = None
    dataset: str | None = None


class Prediction(BaseModel):
    selected: str
    probabilities: dict[str, float]
