# Book of Answers Skill 答案之书

A self-contained, offline, **zero-dependency** FinChip Studio Skill. Ask
「答案之书 / The Book of Answers」 a question and it returns exactly one curated
cryptic/wisdom answer in Chinese and/or English.

The answer is chosen **deterministically** by hashing the question (plus an
optional `seed`), so the same question + seed always returns the same answer
("the book has decided"). Every answer comes from a fixed inline pool of ~60
sayings — nothing is invented at runtime.

> Entertainment only, not real advice. This Skill does not give medical,
> financial, or legal directives.

## Install

No installation and no `pip` are needed — the Skill uses only the Python
standard library (`json`, `argparse`, `sys`, `hashlib`).

Just confirm you have Python 3.9 or newer:

```bash
python3 --version   # expect Python 3.9+
```

Then clone the repo and run `book_of_answers.py`. On EC2 (Amazon Linux) the
system `python3` is sufficient; there is nothing else to provision.

## Invocation

Pass a JSON file path, or pipe the JSON object on stdin:

```bash
python3 book_of_answers.py examples/ask.json
```

```bash
echo '{"mode":"ask","question":"Should I take the new job?"}' | python3 book_of_answers.py
```

### Input shape

```jsonc
// ask  (seed defaults to 0, lang defaults to "both")
{"mode": "ask", "question": "Should I take the new job offer?", "seed": 0, "lang": "both"}
```

- `question` (required, non-empty string) — the question to ask the book.
- `seed` (optional integer, default `0`) — change it to draw a different answer.
- `lang` (optional `"zh"` | `"en"` | `"both"`, default `"both"`) — `both`
  returns `{zh, en}`; `zh`/`en` returns the single string.

## Success output example

Running `python3 book_of_answers.py examples/ask.json` prints a single JSON
object on stdout and exits `0`:

```json
{"ok": true, "skill": "book-of-answers", "version": "0.1.0", "mode": "ask", "data": {"question": "Should I take the new job offer?", "answer": {"zh": "是时候放下它了", "en": "It is time to let this go"}, "index": 28, "total_answers": 60, "seed": 0, "note": "For reflection/entertainment; not professional advice."}}
```

Because selection is deterministic, running that command again produces
**byte-identical** output. Changing `seed` (see `examples/ask_seed.json`) draws
a different answer:

```json
{"ok": true, "skill": "book-of-answers", "version": "0.1.0", "mode": "ask", "data": {"question": "Should I take the new job offer?", "answer": {"zh": "答案会在明天更清晰", "en": "The answer will be clearer tomorrow"}, "index": 49, "total_answers": 60, "seed": 7, "note": "For reflection/entertainment; not professional advice."}}
```

## Error handling

The whole program is wrapped so a Python traceback is never printed. On any
failure the Skill prints a structured envelope and exits `1`:

```json
{"ok": false, "skill": "book-of-answers", "version": "0.1.0", "error": {"code": "BAD_INPUT", "message": "Missing required non-empty 'question' (string)."}}
```

Error codes:

- `BAD_INPUT` — input is not valid JSON, is missing/empty `question`, or has a
  bad `seed`/`lang`.
- `UNKNOWN_MODE` — `mode` is not `ask`.
- `INTERNAL` — any unexpected failure (still returned as a clean envelope).

Success is `ok:true` + exit `0`; every error is `ok:false` + exit `1`.

## GitHub repo naming suggestion

`finchip-book-of-answers-skill`
