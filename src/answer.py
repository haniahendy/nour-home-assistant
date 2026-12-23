"""Retrieve, then answer extractively or refuse. No generation, so nothing can be invented."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import gate  # noqa: E402
from retrieve import Index  # noqa: E402
from text import is_arabic, tokens  # noqa: E402

MIN_SCORE = 0.0          # the fused score is a rank sum, so relevance is enforced by coverage and the gate
MIN_COVERAGE = 0.25      # share of the question's content words the passage must contain
MIN_IDF = 1.8            # the passage must match at least one word that is not shop boilerplate
SAME_DOC_RATIO = 0.5    # a second section from the same document is added when it scores close

DOC_AR = {"returns": "الاسترجاع", "shipping": "الشحن", "sizing": "المقاسات",
          "payment": "الدفع", "tracking": "التتبع", "catalogue": "الكتالوج"}

REFUSAL_EN = ("The shop's documents do not answer that. I can help with returns, shipping, sizes, payment, "
              "order tracking and the catalogue; for anything else, message the shop directly.")
REFUSAL_AR = ("المستندات اللي عندي مابتجاوبش على السؤال ده. أقدر أساعدك في الاسترجاع والشحن والمقاسات والدفع "
              "وتتبع الطلب والكتالوج، وأي حاجة تانية الأفضل تبعت للمتجر مباشرة.")


class Assistant:
    def __init__(self, index=None, min_score=MIN_SCORE):
        self.index = index or Index()
        self.min_score = min_score

    def ask(self, question):
        lang = "ar" if is_arabic(question) else "en"
        if not tokens(question):
            return self._refusal(lang, [])
        hits = self.index.hybrid_search(question, k=4, lang=lang)
        q_all = list(dict.fromkeys(tokens(question)))
        q = [t for t in q_all if t not in gate.GENERIC] or q_all
        coverage = 0.0
        if hits and q:
            covered = [t for t in q if t in set(hits[0][1]["tokens"])]
            coverage = len(covered) / len(q)
        best_idf = max((self.index.idf(t) for t in q if t in self.index.df), default=0.0)
        if not hits or hits[0][0] < self.min_score or coverage < MIN_COVERAGE or best_idf < MIN_IDF:
            return self._refusal(lang, hits)
        top_score, top_chunk = hits[0]
        quoted = [c for s_, c in hits if c["doc"] == top_chunk["doc"] and s_ >= top_score * SAME_DOC_RATIO][:3]
        ok, reason = gate.check(question,
                                " ".join(c["section"] + " " + c["text"] for c in quoted),
                                set().union(*[set(c["tokens"]) for c in quoted]))
        if not ok:
            return self._refusal(lang, hits, reason)
        score, top = hits[0]
        parts = [top]
        for s, c in hits[1:]:
            if len(parts) >= 3:
                break
            if c["doc"] == top["doc"] and s >= score * SAME_DOC_RATIO and c["section"] not in [p["section"] for p in parts]:
                parts.append(c)
        body = "\n\n".join(f"{p['section']}: {p['text']}" for p in parts)
        if lang == "ar":
            text = f"من سياسة {DOC_AR.get(top['doc'], top['doc'])}:\n\n{body}"
        else:
            text = f"From the {top['doc']} policy:\n\n{body}"
        return {"answer": text, "refused": False, "lang": lang,
                "sources": [{"doc": p["doc"], "section": p["section"]} for p in parts],
                "score": round(score, 3)}

    def _refusal(self, lang, hits, reason="nothing relevant found"):
        return {"answer": REFUSAL_AR if lang == "ar" else REFUSAL_EN, "refused": True, "lang": lang,
                "reason": reason,
                "sources": [{"doc": c["doc"], "section": c["section"]} for _, c in hits],
                "score": round(hits[0][0], 3) if hits else 0.0}


if __name__ == "__main__":
    a = Assistant()
    for q in ["How long do I have to return an item?", "الاسترجاع كام يوم؟", "Do you sell curtains?"]:
        r = a.ask(q)
        print(f"Q: {q}\n  refused={r['refused']} score={r['score']}\n  {r['answer'][:160]}\n")
