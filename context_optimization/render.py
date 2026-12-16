import re

from .schema import Decision

_SENTENCE_END = re.compile(r"""(?<=[.!?])(?:["'”’)]*)\s+""")


_USER_TURN = re.compile(r"^user: ", re.MULTILINE)


def turn_start(decision: Decision) -> int:
    """Offset of the last user message when only that message may receive sentences."""
    if decision.insert != "last_turn":
        return 0
    return max((match.end() for match in _USER_TURN.finditer(decision.text)), default=0)


def boundaries(decision: Decision) -> dict[str, int]:
    offsets = decision.boundaries
    if offsets is None:
        start = turn_start(decision)
        ends = [match.end() for match in _SENTENCE_END.finditer(decision.text[start:])]
        offsets = [0] if decision.insert == "start" else [start + end for end in ends or [0]]
    return {f"b{i}": offset for i, offset in enumerate(offsets)}


def boundary_windows(decision: Decision) -> list[dict[str, str]]:
    text = decision.text
    start = turn_start(decision)
    return [
        {"id": key, "left": text[max(start, offset - 80):offset].strip(),
         "right": text[offset:offset + 80].strip()}
        for key, offset in boundaries(decision).items()
    ]


def render(decision: Decision, additions: list[dict], *, mark: bool = False) -> str:
    text = decision.text
    slots = boundaries(decision)
    by_offset: dict[int, list[str]] = {}
    for addition in additions:
        sentence = addition["sentence"].strip()
        if not sentence:
            raise ValueError("sentence is empty")
        if mark:
            sentence = f"<<ADDED>> {sentence} <</ADDED>>"
        by_offset.setdefault(slots[addition["boundary_id"]], []).append(sentence)
    pieces = []
    cursor = 0
    for offset, sentences in sorted(by_offset.items()):
        pieces.append(text[cursor:offset])
        inserted = " ".join(sentences)
        before = "" if offset == 0 or text[offset - 1:offset].isspace() else " "
        after = "\n\n" if offset == 0 else "" if text[offset:offset + 1].isspace() else " "
        pieces.append(f"{before}{inserted}{after}")
        cursor = offset
    return "".join([*pieces, text[cursor:]])
