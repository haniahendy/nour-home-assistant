# Nour Home support assistant

A customer-support assistant for a small online shop, answering only from the shop's own documents in **English and
Egyptian Arabic**, and refusing when the documents do not contain the answer. It is a demo shop: the products,
policies and order numbers are invented for this sample.

Saved session, visible without installing anything: **https://haniahendy.github.io/nour-home-assistant/**

## What it does

- Retrieves from six policy documents (returns, shipping, sizes, payment, tracking, catalogue), each written in
  English and Arabic, using **BM25 and a dense multilingual retriever fused with reciprocal rank fusion**, so a
  question phrased differently from the document can still land on it.
- Answers **only from the shop's documents and cites the passage** it used, with its section and page. It does not
  generate new sentences, so every quoted sentence is the shop's own wording. That is not the same as being right:
  quoting a passage does not make the passage relevant, and the evaluation below records the questions it still
  answers wrongly and the refusals it still misses.
- Refuses in the question's language when nothing relevant is retrieved, or when the retrieved passage covers too
  little of the question.
- Handles Egyptian dialect and Arabizi questions through a small word bridge (`3ayez arga3`, `kam youm`, `el shahn
  bekam`, `ma2as`), plus Arabic normalisation (alef forms, ta marbuta, diacritics, tatweel).
- Runs with **no API key and no paid service**. The dense retriever is a local sentence-embedding model
  (`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, about 470 MB downloaded once by
  `sentence-transformers` on first run). If that dependency is missing, the assistant still runs on BM25 alone.

## Run it

```bash
pip install -r requirements.txt   # sentence-transformers + numpy; first run downloads the ~470 MB model
python3 app/server.py          # http://127.0.0.1:8000  chat UI + POST /ask
python3 src/evaluate.py        # runs the 50-question evaluation set, writes eval/report.json
python3 src/transcript.py      # regenerates the saved session in demo/
python3 tests/test_chatbot.py  # 27 checks
python3 src/evaluate.py --set eval/questions_heldout.jsonl --out eval/report_heldout.json
```

`POST /ask {"question": "الشحن جوه مصر بكام؟"}` returns:

```json
{"answer": "من سياسة الشحن: ...", "refused": false, "lang": "ar",
 "sources": [{"doc": "shipping", "section": "داخل مصر"}], "score": 1.53}
```

## Evaluation

Two sets, both in `eval/`:

- **Tuned set** (`questions.jsonl`, 50 questions) — written first and used to choose the thresholds.
- **Held-out set** (`questions_heldout.jsonl`, 42 questions) — written after the fixes and run once. These are the
  numbers to trust.

| Metric | Before (tuned, BM25) | After gate + Arabic (tuned) | After (held-out, BM25) | **Now (held-out, BM25 + dense)** |
|---|---|---|---|---|
| Answer accuracy | 71.8% | 79.5% | 64.7% | **61.8%** |
| English accuracy | 88.9% | 83.3% | 68.8% | **68.8%** |
| Arabic accuracy | 57.1% | 76.2% | 61.1% | **55.6%** |
| Refusal correctness | 63.6% | 72.7% | 62.5% | **75.0%** |
| Hallucination rate | 36.4% | 27.3% | 37.5% | **25.0%** |
| Unsupported answer rate | 12.8% | 5.1% | 8.8% | **5.9%** |
| Wrong refusal rate | 15.4% | 15.4% | 26.5% | **32.4%** |

Read the last column: it is the only one measured on questions written after every change. Fusing the dense ranking
with BM25 bought the thing it was added for — refusals up (62.5% → 75.0%), hallucination down (37.5% → 25.0%), near
misses 80% refused — and cost answer accuracy (64.7% → 61.8%), because the dense ranker sometimes promotes a
plausible passage the lexical ranker had ranked correctly. That trade is reported, not hidden.

The 42 held-out questions were run once, after the fusion was in place, and have not been used to change anything.

### What changed between the two columns

1. **A gate that checks the passage answers the question.** Retrieval now has to satisfy an answer-type test: a
   price question must land on a passage with an amount, a duration question on a passage with days or hours, a date
   question on a passage with a month, and the passage must mention at least half of the question's specific words.
   Near-miss refusals went from 37.5% to 62.5% on the tuned set and 60% on the held-out set.
2. **Arabic normalisation and retrieval.** Light stemming (definite article and common suffixes), a domain synonym
   table (شحن/توصيل, استرجاع/ارجاع, سعر/بكام), and an Arabizi dictionary grown from 30 to 70 entries. Arabic accuracy
   went from 57.1% to 76.2% on the tuned set, and 61.1% on the held-out set.

### Failure table

A recruiter should see what it still gets wrong, so here are the current failure modes with real examples.

| Question | What it does | Why |
|---|---|---|
| "Do you have a shop in Alexandria I can visit?" | quotes Alexandria delivery times | the passage mentions Alexandria; a branch is not in the documents |
| "بتعملوا خصم للطلبة؟" (student discount) | quotes the discount-codes paragraph | both share the word خصم; a student discount is not offered |
| "How quickly do I get my money back after a return?" | quotes the refund-timing section, but the question needs the return route too | one passage per answer, no cross-document join |
| "كم ساعة الشحن للخليج؟" | refuses | the dialect word for hours is not in the documents |
| "law 3ayez arg3 el 7aga, kam youm?" | refuses | Arabizi outside the 70-word bridge |

### The errors, honestly

- **Near misses still slip through.** "Do you have a shop in Alexandria?" finds the delivery times for Alexandria,
  and "في خصم للطلبة؟" finds the discount-codes paragraph, because the passages share the question's words. The gate
  catches most of these but not all: three of eleven refusal questions on the tuned set and three of eight on the
  held-out set are answered anyway.
- **Unsupported answers** are the right document with the wrong section quoted, for example a price question that
  returned the size table (2 on the tuned set, 3 on the held-out set).
- **Wrong refusals** are mostly questions that need two documents at once ("how quickly do I get my money back after
  a return" needs the refund timing and the return route) and Arabizi that the 70-entry dictionary does not cover.
- **Arabic is still behind English** (61.1% against 68.8% on held-out). Short Arabic questions carry few content
  words, so one missing word is a large share of the question.

## Limits

- **Extractive, so it can be unhelpful even when it is right.** It quotes a whole section rather than the one
  sentence, and it cannot combine two documents (for example "what would return shipping cost me on a 1,600 pound
  order" needs the shipping threshold and the return fee).
- **Lexical retrieval, no embeddings.** Synonyms fail: "refund" and "money back" find the returns document, but
  "reimburse" does not. A dense retriever would fix some of the near-miss hallucinations and cost the ability to run
  with zero dependencies.
- **One demo shop, six documents, invented policies.** Nothing here is legal or commercial advice, and the numbers
  above describe this document set only.
- **No conversation memory.** Each turn is answered independently, so a follow-up like "and for a king size?" loses
  the previous question's context unless it repeats the words.
- **The dense model is a 470 MB download** and adds torch to the install. That is the cost of running without a key;
  with the dependency absent the code falls back to BM25 and the numbers in the "held-out, BM25" column apply.
- **No generation backend shipped.** The code is structured so a model can be added behind `Assistant.ask`, but the
  published numbers are for the extractive path only, because that is what runs without a key.

## Layout

```
docs/          six policy documents, English and Arabic
src/text.py    normalisation, Arabizi bridge, tokenisation
src/retrieve.py  chunking + BM25
src/answer.py  retrieval, source selection, refusal policy
src/evaluate.py  evaluation harness and metrics
src/transcript.py  regenerates the saved session
app/server.py  stdlib HTTP server + chat UI
eval/          questions.jsonl and report.json
demo/          the saved session served by GitHub Pages
```

Code: MIT (see `LICENSE`). Demo shop data: invented for this sample.
