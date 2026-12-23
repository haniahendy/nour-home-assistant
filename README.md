# Nour Home support assistant

A customer-support assistant for a small online shop, answering only from the shop's own documents in **English and
Egyptian Arabic**, and refusing when the documents do not contain the answer. It is a demo shop: the products,
policies and order numbers are invented for this sample.

Saved session, visible without installing anything: **https://haniahendy.github.io/nour-home-assistant/**

## What it does

- Retrieves from six policy documents (returns, shipping, sizes, payment, tracking, catalogue), each written in
  English and Arabic.
- Answers **extractively**: it returns the passage that answers the question, with its section as the source. It never
  generates new sentences, so it cannot state a fact that is not in the documents.
- Refuses in the question's language when nothing relevant is retrieved, or when the retrieved passage covers too
  little of the question.
- Handles Egyptian dialect and Arabizi questions through a small word bridge (`3ayez arga3`, `kam youm`, `el shahn
  bekam`, `ma2as`), plus Arabic normalisation (alef forms, ta marbuta, diacritics, tatweel).
- Runs with **no API key and no network**: pure Python standard library, BM25 over 44 passages.

## Run it

```bash
python3 app/server.py          # http://127.0.0.1:8000  chat UI + POST /ask
python3 src/evaluate.py        # runs the 50-question evaluation set, writes eval/report.json
python3 src/transcript.py      # regenerates the saved session in demo/
python3 tests/test_chatbot.py  # 25 checks
```

`POST /ask {"question": "الشحن جوه مصر بكام؟"}` returns:

```json
{"answer": "من سياسة الشحن: ...", "refused": false, "lang": "ar",
 "sources": [{"doc": "shipping", "section": "داخل مصر"}], "score": 1.53}
```

## Evaluation

50 questions: 39 answerable (18 English, 18 Arabic, 3 Arabizi) and 11 that must be refused, of which 2 are
out of scope (nothing related in the documents) and 9 are near misses (the documents talk about the topic but do not
answer the question, such as a student discount or a shop in Alexandria).

| Metric | Result |
|---|---|
| Answer accuracy (all facts present) | **71.8%** — English 88.9%, Arabic 57.1% |
| Refusal correctness | **63.6%** — out of scope 100%, near miss 50% |
| Hallucination rate (answered when it should refuse) | **36.4%** (4 of 11) |
| Unsupported answer rate (answered, expected fact missing) | 12.8% |
| Wrong refusal rate (refused an answerable question) | 15.4% |

Thresholds were chosen on this set (BM25 score ≥ 1.3, question coverage ≥ 0.25, at least one informative word
matched), so the numbers are optimistic and a held-out set would be lower.

### The errors, honestly

- **Near misses are the real failure mode.** "Do you offer student discounts?" retrieves the *discount codes*
  paragraph, and "Do you have a shop in Alexandria?" retrieves *delivery times* for Alexandria. Both passages share
  the vocabulary of the question, so a lexical retriever cannot tell that they answer a different question. All four
  hallucinated answers are this case.
- **Arabic is much weaker than English** (57.1% against 88.9%). Arabic questions are short and the dialect words
  often do not appear in the documents, so the right passage ranks lower and the second-best passage is sometimes
  returned instead.
- **Arabizi is the weakest slice**: 1 of 3 correct. The word bridge is a 30-entry dictionary, not a transliteration
  model.
- **Unsupported answers** (5 of 39) are cases where the right document was found but the wrong section was quoted,
  for example a price question that returned the size table.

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
