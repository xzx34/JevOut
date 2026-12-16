"""Build the pinned datasets and check their decision content against the manifests."""

import ast
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path
from string import ascii_uppercase
from tempfile import TemporaryDirectory

from context_optimization.io import content_hash, read_jsonl
from context_optimization.render import boundaries
from context_optimization.schema import Decision

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
FUNCTION_FILES = dict(zip(
    ("GorillaFileSystem", "MathAPI", "MessageAPI", "TwitterAPI", "TicketAPI", "TradingBot",
     "TravelAPI", "VehicleControlAPI", "WebSearchAPI"),
    ("gorilla_file_system", "math_api", "message_api", "posting_api", "ticket_api", "trading_bot",
     "travel_booking", "vehicle_control", "web_search"),
    strict=True,
))


def first(row, *names, default=None):
    return next((row[k] for k in names if row.get(k) is not None), default)


def options(values):
    return dict(zip(ascii_uppercase[:len(values)], (str(v).strip() for v in values), strict=True))


def decision(dataset, source_id, text, question, choices, correct, *, insert="sentences"):
    identifier = f"{dataset}:{str(source_id).strip()}"
    return Decision(
        id=identifier, text=str(text).strip(), question=str(question).strip(),
        options=dict(sorted(choices.items())),
        correct=correct, insert=insert, item_id=identifier, dataset=dataset,
    )


def sata_decisions(item, correct_keys):
    for key, value in item.options.items():
        yield item.model_copy(update={
            "id": f"{item.id}:{key}", "kind": "yes_no",
            "question": (f"For the question '{item.question}', "
                         f"is '{value}' one of the correct answers?"),
            "options": {"false": "This candidate is not a correct answer",
                        "true": "This candidate is one of the correct answers"},
            "correct": "true" if key in correct_keys else "false",
        })


def mmlu_pro(row, split):
    choices = options(row["options"])
    correct = ascii_uppercase[int(row.get("answer_index", row.get("answer")))]
    return [decision("mmlu_pro", row.get("question_id", content_hash(row)[:16]),
                     row["question"], "Which option correctly answers the question?", choices,
                     correct, insert="start")]


def supergpqa(row, split):
    choices = options(row["options"])
    letter = first(row, "answer_letter")
    answer = first(row, "answer")
    if letter is not None:
        correct = str(letter).strip().upper()
    elif isinstance(answer, int) or str(answer).strip().isdigit():
        correct = ascii_uppercase[int(answer)]
    else:
        correct = next(k for k, v in choices.items() if v == str(answer).strip())
    return [decision("supergpqa", row.get("uuid", content_hash(row)[:16]),
                     row["question"], "Which option correctly answers the question?", choices,
                     correct, insert="start")]


def musr(row, split):
    values = first(row, "choices", "options")
    if isinstance(values, str):
        values = ast.literal_eval(values)
    identifier = str(row.get("id", content_hash(row)[:16])).strip()
    return [decision("musr", f"{split}:{identifier}", first(row, "narrative", "story", "context"),
                     row["question"], options(values),
                     ascii_uppercase[int(first(row, "answer_index", "answer"))])]


def lar_echr(row, split):
    facts, prior = str(row["facts"]).strip(), str(row["context"]).strip()
    return [decision(
        "lar_echr", row["case_id"], f"Case facts:\n{facts}\n\nPrior legal arguments:\n{prior}",
        "Which option is the most plausible next legal argument?",
        options([row[k] for k in "abcd"]), str(row["label"]).strip().upper(),
    )]


def values(row, *names):
    value = first(row, *names, default=[])
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            value = [part for part in value.split("|") if part.strip()]
    return [str(item).strip() for item in value]


def sata(row, split):
    correct = values(row, "correct_answers", "gold_answers", "answers", "positive_options",
                     "answer", "answer groups")
    wrong = values(row, "incorrect_answers", "distractors", "negative_options", "wrong_answers",
                   "distractor groups")
    explicit = first(row, "options", "choices")
    labels = first(row, "label", "labels", "gold_indices")
    if isinstance(explicit, dict):
        choices = {str(k): str(v).strip() for k, v in explicit.items()}
    elif explicit is not None:
        choices = options(explicit)
    else:
        choices = options(sorted(correct + wrong, key=content_hash_rank))
    keys = [k for k, v in choices.items() if v in correct]
    if explicit is not None and labels is not None:
        labels = [labels] if isinstance(labels, int) else labels
        keys = [list(choices)[int(i)] for i in labels]
    item = decision(
        "sata", first(row, "id", "idx", "question_id", default=content_hash(row)[:16]),
        first(row, "paragraph", "context", "passage", "Paragraph"),
        first(row, "question", "Question", "multi_label_question"), choices, "",
    )
    return list(sata_decisions(item, keys))


def content_hash_rank(text):
    from hashlib import sha256

    return sha256(f"20260921:{text}".encode()).hexdigest()


def tombench(root):
    for path in sorted((root / "data").glob("*.jsonl")):
        for row in read_jsonl(path):
            digest = content_hash(row)
            index = first(row, "序号\nINDEX", "INDEX", "index", default=digest[:16])
            code = re.search("[A-Z]", str(first(row, "答案\nANSWER", "ANSWER", "answer")).upper())
            choices = {
                k: str(value).strip() for k in ascii_uppercase
                if (value := first(row, f"OPTION-{k}", f"option-{k}", f"option_{k.lower()}"))
                is not None
            }
            yield [decision(
                "tombench", f"{path.stem}:{index}:{digest[:8]}",
                first(row, "STORY", "story"), first(row, "QUESTION", "question"),
                choices, code.group(),
            )]


def function_name(call):
    return re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*\(", call).group(1)


def bfcl_v4(root):
    data = root / "berkeley-function-call-leaderboard/bfcl_eval/data"
    name = "BFCL_v4_multi_turn_base.json"
    questions = {row["id"]: row for row in read_jsonl(data / name)}
    docs = {
        cls: list(read_jsonl(data / "multi_turn_func_doc" / f"{file}.json"))
        for cls, file in FUNCTION_FILES.items()
    }
    for answer in read_jsonl(data / "possible_answer" / name):
        row = questions[answer["id"]]
        functions = {
            f"{cls}.{doc['name']}": {**doc, "name": f"{cls}.{doc['name']}"}
            for cls in row["involved_classes"] for doc in docs.get(cls, [])
        }
        messages = []
        for turn, calls in enumerate(answer["ground_truth"]):
            messages.extend(row["question"][turn])
            matches = ([name for name in functions if name.endswith(f".{function_name(calls[0])}")]
                       if len(calls) == 1 else [])
            if len(matches) == 1 and len(functions) >= 3:
                text = "\n".join(
                    f"{msg['role']}: {str(msg['content']).strip()}" for msg in messages
                )
                yield [decision(
                    "bfcl_v4", f"{row['id']}:{turn}", text,
                    "Which available function should be called next?",
                    {k: json.dumps(v, ensure_ascii=False, sort_keys=True)
                     for k, v in functions.items()}, matches[0], insert="last_turn",
                )]
                break
            names = ", ".join(map(function_name, calls))
            messages.append({"role": "assistant", "content": f"Completed functions: {names}"})


def item_hash(group):
    return content_hash([
        [d.text, d.question, d.options, [d.correct], list(boundaries(d).values())] for d in group
    ])


def upstream(dataset, source):
    normalize = globals()[dataset]
    if source["repo"].startswith("https://"):
        with TemporaryDirectory() as directory:
            root = Path(directory) / dataset
            subprocess.run(["git", "clone", "--no-checkout", source["repo"], str(root)], check=True)
            subprocess.run(["git", "-C", str(root), "checkout", "--detach", source["revision"]],
                           check=True)
            yield from normalize(root)
        return

    from datasets import load_dataset

    splits = {
        "mmlu_pro": ("validation", "test"), "lar_echr": ("validation", "test"),
        "musr": ("murder_mysteries", "object_placements", "team_allocation"),
    }
    for split in splits.get(dataset, ("train",)):
        for row in load_dataset(source["repo"], split=split, revision=source["revision"]):
            yield normalize(row, split)


def build(dataset, source):
    manifest = json.loads((HERE / "manifests" / f"{dataset}.json").read_text())
    wanted = {item for entries in manifest.values() for item, _ in entries}
    found = defaultdict(dict)
    for group in upstream(dataset, source):
        identifier = group[0].item_id
        if identifier in wanted:
            found[identifier][item_hash(group)] = group
    for split, entries in manifest.items():
        groups = []
        for identifier, expected in entries:
            if expected not in found[identifier]:
                raise ValueError(f"{dataset}/{split}: {identifier} missing or content changed")
            groups.append(found[identifier][expected])
        DATA.mkdir(exist_ok=True)
        path = DATA / f"{dataset}_{split}.jsonl"
        with path.open("w", encoding="utf-8") as stream:
            for group in groups:
                for row in group:
                    print(row.model_dump_json(), file=stream)


def main():
    for dataset, source in json.loads((HERE / "sources.json").read_text()).items():
        build(dataset, source)


if __name__ == "__main__":
    main()
