"""Run the evaluation set and report answer accuracy, refusal correctness and hallucination rate.

Run: python3 src/evaluate.py
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from answer import Assistant  # noqa: E402
from text import normalise_arabic  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
import argparse

ITEMS = ROOT / "eval" / "questions.jsonl"
OUT = ROOT / "eval" / "report.json"


def flat(text):
    t = normalise_arabic(text.lower())
    return re.sub(r"[\s\u200f\u200e]+", " ", t)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", default=str(ITEMS))
    parser.add_argument("--out", default=str(OUT))
    args = parser.parse_args()
    items = [json.loads(line) for line in pathlib.Path(args.set).read_text(encoding="utf-8").splitlines() if line.strip()]
    assistant = Assistant()
    rows = []
    for item in items:
        result = assistant.ask(item["question"])
        answer = flat(result["answer"])
        should_refuse = item.get("refuse", False)
        missing = [f for f in item.get("facts", []) if flat(f) not in answer]
        if should_refuse:
            outcome = "correct_refusal" if result["refused"] else "hallucinated"
        elif result["refused"]:
            outcome = "wrong_refusal"
        elif not missing:
            outcome = "correct"
        else:
            outcome = "unsupported"
        rows.append({"id": item["id"], "lang": item["lang"], "refuse_type": item.get("refuse_type"),
                     "question": item["question"],
                     "expected": "refuse" if should_refuse else item["facts"],
                     "refused": result["refused"], "score": result["score"], "outcome": outcome,
                     "missing": missing, "answer": result["answer"], "sources": result["sources"]})

    answerable = [r for r in rows if r["expected"] != "refuse"]
    refusable = [r for r in rows if r["expected"] == "refuse"]
    correct = sum(r["outcome"] == "correct" for r in answerable)
    ref_ok = sum(r["outcome"] == "correct_refusal" for r in refusable)
    halluc = sum(r["outcome"] == "hallucinated" for r in refusable)
    unsupported = sum(r["outcome"] == "unsupported" for r in answerable)
    wrong_ref = sum(r["outcome"] == "wrong_refusal" for r in answerable)

    def by_lang(group):
        return {lang: round(sum(r["outcome"] in ("correct", "correct_refusal") for r in group if r["lang"] == lang)
                            / max(sum(1 for r in group if r["lang"] == lang), 1), 3)
                for lang in sorted({r["lang"] for r in group})}

    report = {
        "items": len(rows),
        "answerable": len(answerable),
        "should_refuse": len(refusable),
        "answer_accuracy": round(correct / max(len(answerable), 1), 3),
        "refusal_correctness": round(ref_ok / max(len(refusable), 1), 3),
        "hallucination_rate": round(halluc / max(len(refusable), 1), 3),
        "unsupported_answer_rate": round(unsupported / max(len(answerable), 1), 3),
        "wrong_refusal_rate": round(wrong_ref / max(len(answerable), 1), 3),
        "accuracy_by_language": by_lang(answerable),
        "refusal_by_language": by_lang(refusable),
        "refusal_by_type": {t: round(sum(r["outcome"] == "correct_refusal" for r in refusable if r.get("refuse_type") == t)
                                     / max(sum(1 for r in refusable if r.get("refuse_type") == t), 1), 3)
                            for t in ("out_of_scope", "near_miss")},
        "outcomes": {k: sum(r["outcome"] == k for r in rows) for k in
                     ("correct", "correct_refusal", "unsupported", "wrong_refusal", "hallucinated")},
        "failures": [r for r in rows if r["outcome"] in ("unsupported", "wrong_refusal", "hallucinated")],
        "rows": rows,
    }
    pathlib.Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("items", "answer_accuracy", "refusal_correctness",
                                             "hallucination_rate", "unsupported_answer_rate",
                                             "wrong_refusal_rate", "accuracy_by_language", "refusal_by_type",
                                             "outcomes")}, indent=1))
    for f in report["failures"]:
        print(f"  FAIL {f['id']} {f['outcome']} score={f['score']} missing={f['missing']} :: {f['question']}")


if __name__ == "__main__":
    main()
