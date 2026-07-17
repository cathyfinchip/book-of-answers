---
name: book-of-answers
description: Use when the user wants a fun oracle-style answer to a question — 「答案之书 / The Book of Answers」 returns exactly one curated cryptic/wisdom answer (Chinese and/or English), chosen deterministically by hashing the question plus an optional seed. The same question + seed always yields the same answer. Fully offline; no network, no API keys. Entertainment only, not real advice.
---

# Book of Answers 答案之书

A self-contained, zero-dependency (Python standard library only) oracle. The
user asks a question and the book returns one curated answer drawn from a fixed
inline pool. It runs fully offline: there are no network calls and no API keys.

Selection is deterministic — the answer comes from hashing the question (plus an
optional `seed`), so the SAME question + seed ALWAYS returns the SAME answer
("the book has decided"). Changing the seed gives a different draw.

This is for reflection / entertainment only. It is NOT professional advice.

## Fixed Flow

When the user asks a yes/no, should-I, or open reflective question and wants the
book's answer, do not offer execution-mode choices. Build one JSON input object
and call `book_of_answers.py`.

1. Set `mode` to `ask`.
2. Put the user's question in `question` (required, non-empty).
3. Optionally set `seed` (integer, default `0`) to draw a different answer.
4. Optionally set `lang` to `zh`, `en`, or `both` (default `both`).
5. Call the runner and read the single JSON object it prints on stdout.

## How to call book_of_answers.py

Pass a JSON file path, or pipe the JSON object on stdin:

```bash
python3 book_of_answers.py examples/ask.json
```

```bash
echo '{"mode":"ask","question":"Should I take the new job?"}' | python3 book_of_answers.py
```

### Mode

- `ask` — `{mode, question, seed?, lang?}`. Returns `data.question`,
  `data.answer` (if `lang` is `both` an object `{zh, en}`; otherwise the single
  string), `data.index`, `data.total_answers`, `data.seed`, and a `data.note`.

## Success

On success the runner prints one JSON object and exits 0:

```text
result.ok == true
result.skill == "book-of-answers"
result.mode == "ask"
result.data is present
```

Machine-checkable:

```text
data.index is an integer in [0, data.total_answers)
data.answer is one of the bundled answers (never invented)
same question + seed => byte-identical output on every run
```

On any error the runner prints `{"ok": false, ..., "error": {"code", "message"}}`
and exits 1. It never prints a Python traceback. Error codes: `BAD_INPUT`,
`UNKNOWN_MODE`, `INTERNAL`.
