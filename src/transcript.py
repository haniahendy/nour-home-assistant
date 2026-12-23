"""Run a scripted session through the assistant and save it as a static transcript.

The demo page has to be visible without running anything, so the transcript is committed and rendered into
demo/index.html. Run: python3 src/transcript.py
"""
import html
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from answer import Assistant  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
SESSION = [
    ("en", "How long do I have to return an item?"),
    ("en", "It arrived on 12 December."),
    ("ar", "الاسترجاع بياخد كام يوم لحد ما الفلوس ترجع؟"),
    ("ar", "الشحن للخليج بكام وبياخد قد ايه؟"),
    ("en", "What size duvet cover do I need for a king bed?"),
    ("en", "Can I pay cash on delivery?"),
    ("ar", "kam youm el estbdal w law el ma2as ghalat?") ,
    ("en", "My tracking has not moved for four days, what do I do?"),
    ("ar", "عندكم ستائر؟"),
    ("en", "Do you offer student discounts?"),
    ("en", "What is the price of the towel set of four?"),
    ("ar", "المخدات هتتوفر امتى؟"),
]


def main():
    assistant = Assistant()
    rows = []
    for lang, question in SESSION:
        result = assistant.ask(question)
        rows.append({"lang": lang, "question": question, "answer": result["answer"],
                     "refused": result["refused"], "sources": result["sources"], "score": result["score"]})
    (ROOT / "demo" / "transcript.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")

    bubbles = []
    for r in rows:
        bubbles.append(f'<div class="msg user" dir="{"rtl" if r["lang"] == "ar" else "ltr"}">{html.escape(r["question"])}</div>')
        meta = ("no answer in the documents" if r["refused"] else
                "source: " + ", ".join(f'{s["doc"]} / {s["section"]}' for s in r["sources"]))
        body = html.escape(r["answer"]).replace("\n", "<br>")
        bubbles.append(f'<div class="msg bot{" refused" if r["refused"] else ""}" dir="{"rtl" if r["lang"] == "ar" else "ltr"}">{body}'
                       f'<div class="meta">{html.escape(meta)}</div></div>')

    HELD = json.loads((ROOT / "eval" / "report_heldout.json").read_text())
    DENSE = json.loads((ROOT / "eval" / "report_heldout_dense.json").read_text())
    TUNED = json.loads((ROOT / "eval" / "report.json").read_text())
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nour Home support assistant - saved session</title>
<style>
  :root {{ --bg:#0f1419; --card:#161d24; --line:#243039; --ink:#eef2f6; --muted:#93a4b4; --accent:#5cc8a1; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink); font-family:-apple-system,"Segoe UI",Roboto,Arial,sans-serif; }}
  .wrap {{ max-width:760px; margin:0 auto; padding:22px 16px 50px; }}
  h1 {{ font-size:19px; margin:0 0 4px; }}
  p.note {{ color:var(--muted); font-size:12.5px; margin:0 0 6px; }}
  .banner {{ border:1px solid var(--line); background:var(--card); border-radius:10px; padding:10px 12px;
             font-size:12.5px; color:var(--muted); margin:14px 0 18px; }}
  .msg {{ padding:10px 13px; border-radius:12px; max-width:88%; font-size:14px; line-height:1.55; margin-bottom:10px; }}
  .user {{ margin-left:auto; background:#22303b; }}
  .bot {{ background:var(--card); border:1px solid var(--line); }}
  .bot.refused {{ border-color:#6b4a3a; }}
  .meta {{ font-size:11px; color:var(--muted); margin-top:6px; }}
  footer {{ color:var(--muted); font-size:12px; border-top:1px solid var(--line); margin-top:26px; padding-top:12px; }}
  table.eval {{ border-collapse:collapse; font-size:11.5px; margin-bottom:8px; }}
  table.eval th, table.eval td {{ border:1px solid var(--line); padding:4px 7px; text-align:left; }}
  table.eval th {{ color:var(--ink); font-weight:600; }}
  a {{ color:var(--accent); }}
</style>
</head>
<body>
<div class="wrap">
  <h1>Nour Home support assistant</h1>
  <p class="note">A saved session, not a live model: every answer below was produced by the retrieval code in
     <code>src/</code> against the shop documents in <code>docs/</code>. The assistant answers only from those
     documents and cites the passage it used. That does not make it right: it still answers some questions with a
     passage that shares the words but not the meaning, and it still misses some refusals. The numbers below are the
     measure of that.</p>
  <div class="banner">Demo shop. The products, policies and order numbers are invented for this sample. Nothing here
     is a real shop's policy.</div>
  {chr(10).join(bubbles)}
  <footer>
    <table class="eval">
      <tr><th>Build</th><th>Questions</th><th>Answer accuracy</th><th>Refusal correctness</th><th>Hallucination</th></tr>
      <tr><td>BM25 only</td><td>{HELD["items"]} held-out</td><td>{HELD["answer_accuracy"]:.1%}</td>
          <td>{HELD["refusal_correctness"]:.1%}</td><td>{HELD["hallucination_rate"]:.1%}</td></tr>
      <tr><td>BM25 + dense (fused)</td><td>{DENSE["items"]} held-out</td><td>{DENSE["answer_accuracy"]:.1%}</td>
          <td>{DENSE["refusal_correctness"]:.1%}</td><td>{DENSE["hallucination_rate"]:.1%}</td></tr>
      <tr><td>BM25 + dense (fused)</td><td>{TUNED["items"]} tuned, not out of sample</td>
          <td>{TUNED["answer_accuracy"]:.1%}</td><td>{TUNED["refusal_correctness"]:.1%}</td>
          <td>{TUNED["hallucination_rate"]:.1%}</td></tr>
    </table>
    <p>Each row is a different build on a different question set; the tuned row is shown only for completeness and is
    not out of sample. Code MIT. Run it locally with <code>python3 app/server.py</code>.</p>
  </footer>
</div>
</body>
</html>
"""
    (ROOT / "demo" / "index.html").write_text(page, encoding="utf-8")
    refused = sum(r["refused"] for r in rows)
    print(f"wrote demo/transcript.json and demo/index.html: {len(rows)} turns, {refused} refusals")


if __name__ == "__main__":
    main()
