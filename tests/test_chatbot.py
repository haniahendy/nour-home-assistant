"""Unit tests for normalisation, retrieval, refusal behaviour and the evaluation maths."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from answer import Assistant  # noqa: E402
from retrieve import Index  # noqa: E402
from text import is_arabic, normalise_arabic, tokens  # noqa: E402

failures = []


def check(name, cond, detail=""):
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else f"  <- {detail}"))
    if not cond:
        failures.append(name)


check("arabic normalisation unifies alef", normalise_arabic("أسترجاع") == normalise_arabic("استرجاع"))
check("arabic normalisation maps ta marbuta", normalise_arabic("ساعة") == normalise_arabic("ساعه"))
check("arabic normalisation strips diacritics", normalise_arabic("مَقاس") == normalise_arabic("مقاس"))
check("arabizi bridge maps a dialect word", "ارجع" in tokens("3ayez arga3"))
check("arabic stemming strips the definite article", "استرجاع" in tokens("الاسترجاع"))
check("language detection: arabic", is_arabic("الشحن بكام؟"))
check("language detection: arabizi is latin", not is_arabic("kam youm el estbdal?"))
check("stopwords are dropped", "how" not in tokens("how long is the return"))

index = Index()
check("documents chunk into passages", len(index.chunks) > 30, len(index.chunks))
check("both languages are indexed", {c["lang"] for c in index.chunks} == {"en", "ar"})
check("english query finds the returns document", index.search("how long do I have to return an item")[0][1]["doc"] == "returns")
check("arabic query finds the shipping document", index.search("الشحن جوه مصر بكام")[0][1]["doc"] == "shipping")
check("nonsense query retrieves nothing", index.search("who won the football match") == [])

assistant = Assistant()
answered = assistant.ask("How long do I have to return an item?")
check("answerable question is answered", not answered["refused"])
check("answer cites a source", bool(answered["sources"]))
check("answer contains the return window", "30 days" in answered["answer"])
refused = assistant.ask("Do you sell curtains?")
check("out of scope question is refused", refused["refused"])
check("refusal is in the question's language", "documents" in refused["answer"])
check("arabic question gets an arabic answer", assistant.ask("الاسترجاع كام يوم؟")["lang"] == "ar")
check("empty question is refused", assistant.ask("   " )["refused"])
check("extractive answers quote the documents", "30 days" in assistant.ask("how long can I return an item").get("answer", ""))

report = json.loads((ROOT / "eval" / "report.json").read_text(encoding="utf-8"))
check("evaluation covers 50 questions", report["items"] == 50, report["items"])
heldout = json.loads((ROOT / "eval" / "report_heldout.json").read_text(encoding="utf-8"))
check("held-out set has its own report", heldout["items"] == 42, heldout["items"])
check("held-out is reported separately from the tuned set", "held-out" in (ROOT / "README.md").read_text().lower())
check("evaluation has both languages", set(report["accuracy_by_language"]) == {"en", "ar"})
check("hallucination rate is a share", 0 <= report["hallucination_rate"] <= 1)
check("reported outcomes add up", sum(report["outcomes"].values()) == report["items"], report["outcomes"])
check("every failure is recorded with a question", all(f["question"] for f in report["failures"]))
check("transcript exists and has turns", len(json.loads((ROOT / "demo" / "transcript.json").read_text())) >= 10)

print()
if failures:
    print(f"{len(failures)} check(s) failed: {', '.join(failures)}")
    sys.exit(1)
print("all checks passed")
