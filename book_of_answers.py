#!/usr/bin/env python3
"""
FinChip Studio Skill: book-of-answers

「答案之书 / The Book of Answers」 — a self-contained, offline, zero-dependency
oracle. Ask a question and the book returns exactly one curated cryptic/wisdom
answer. Accepts a single JSON object on stdin (or as a file argument) and
dispatches on its `mode` field:

- ask: return one bundled answer chosen deterministically from the question.

The answer is chosen by hashing the question (plus an optional seed), so the
SAME question + seed ALWAYS yields the SAME answer ("the book has decided").
The pool of answers is bundled inline, so the Skill never touches the network
and needs no API keys. Python standard library only.

This is for reflection / entertainment only. It is NOT professional advice.

Output envelope (deterministic):
  success -> {"ok": true,  "skill": ..., "version": ..., "mode": ..., "data": {...}}
  error   -> {"ok": false, "skill": ..., "version": ..., "error": {"code": ..., "message": ...}}
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from typing import Any, Dict, List, Optional

SKILL_NAME = "book-of-answers"
SKILL_VERSION = "0.1.0"

VALID_MODES = ("ask",)
VALID_LANGS = ("zh", "en", "both")


class BookError(Exception):
    """Raised for user-facing errors. `code` becomes the error envelope code."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


# ---------------------------------------------------------------------------
# The bundled Book of Answers. Every answer the Skill ever returns comes from
# this list — nothing is invented at runtime. Kept non-offensive and free of
# medical / financial / legal directives.
# ---------------------------------------------------------------------------

ANSWERS: List[Dict[str, str]] = [
    {"zh": "答案是肯定的", "en": "Yes, absolutely"},
    {"zh": "现在还不是时候", "en": "The time is not yet right"},
    {"zh": "再等等，会有转机", "en": "Wait — things will turn"},
    {"zh": "相信你的第一直觉", "en": "Trust your first instinct"},
    {"zh": "答案就在你心里", "en": "The answer is already within you"},
    {"zh": "不要着急做决定", "en": "Do not rush the decision"},
    {"zh": "顺其自然会更好", "en": "Let it unfold naturally"},
    {"zh": "这需要更多耐心", "en": "This will take more patience"},
    {"zh": "放手，你会轻松许多", "en": "Let go, and you will feel lighter"},
    {"zh": "先照顾好自己", "en": "Take care of yourself first"},
    {"zh": "机会稍纵即逝，把握它", "en": "Seize the moment before it passes"},
    {"zh": "退一步海阔天空", "en": "Step back and the view widens"},
    {"zh": "答案会在梦中出现", "en": "The answer will come in a dream"},
    {"zh": "换个角度再看看", "en": "Look at it from another angle"},
    {"zh": "结果会超出你的预期", "en": "The outcome will exceed your expectations"},
    {"zh": "别人的意见仅供参考", "en": "Others' opinions are only a reference"},
    {"zh": "答案是否定的", "en": "The answer is no"},
    {"zh": "现在正是时候", "en": "Now is exactly the time"},
    {"zh": "保持沉默是明智的", "en": "Silence would be wise here"},
    {"zh": "勇敢地迈出第一步", "en": "Take the first step bravely"},
    {"zh": "答案藏在细节里", "en": "The answer hides in the details"},
    {"zh": "这件事没那么重要", "en": "This matters less than you think"},
    {"zh": "重要的是过程，而非结果", "en": "The journey matters more than the result"},
    {"zh": "先问问自己真正想要什么", "en": "Ask yourself what you truly want"},
    {"zh": "答案会随时间揭晓", "en": "Time will reveal the answer"},
    {"zh": "别把简单的事想复杂了", "en": "Do not overcomplicate a simple thing"},
    {"zh": "你已经知道答案了", "en": "You already know the answer"},
    {"zh": "再给它一次机会", "en": "Give it one more chance"},
    {"zh": "是时候放下它了", "en": "It is time to let this go"},
    {"zh": "倾听内心的声音", "en": "Listen to your inner voice"},
    {"zh": "好事多磨", "en": "Good things are worth the wait"},
    {"zh": "答案比你想的更接近", "en": "The answer is closer than you think"},
    {"zh": "别害怕改变", "en": "Do not be afraid of change"},
    {"zh": "先睡一觉再说", "en": "Sleep on it before deciding"},
    {"zh": "答案就在眼前", "en": "The answer is right in front of you"},
    {"zh": "保持希望", "en": "Keep your hope alive"},
    {"zh": "这值得你等待", "en": "This is worth waiting for"},
    {"zh": "转个弯，路更宽", "en": "Turn the corner; the road is wider"},
    {"zh": "答案会让你会心一笑", "en": "The answer will make you smile"},
    {"zh": "别为难自己", "en": "Be gentle with yourself"},
    {"zh": "慢慢来，比较快", "en": "Slow down — it is faster that way"},
    {"zh": "答案取决于你的选择", "en": "The answer depends on your choice"},
    {"zh": "相信过程", "en": "Trust the process"},
    {"zh": "现在保持原样最好", "en": "Leave things as they are for now"},
    {"zh": "答案在下一个转角", "en": "The answer is around the next corner"},
    {"zh": "问问最了解你的人", "en": "Ask the one who knows you best"},
    {"zh": "答案是：也许", "en": "The answer is: perhaps"},
    {"zh": "先迈出一小步", "en": "Start with one small step"},
    {"zh": "别急，宇宙自有安排", "en": "Be patient; the universe has a plan"},
    {"zh": "答案会在明天更清晰", "en": "The answer will be clearer tomorrow"},
    {"zh": "你想多了", "en": "You are overthinking it"},
    {"zh": "答案是值得的", "en": "It will be worth it"},
    {"zh": "重新开始也不迟", "en": "It is not too late to begin again"},
    {"zh": "答案就在你踏出的那一步", "en": "The answer lies in the step you take"},
    {"zh": "静下心来，答案自现", "en": "Grow still, and the answer appears"},
    {"zh": "别让恐惧替你做决定", "en": "Do not let fear decide for you"},
    {"zh": "答案是：坚持下去", "en": "The answer is: keep going"},
    {"zh": "这一次，选择你自己", "en": "This time, choose yourself"},
    {"zh": "答案会随缘而至", "en": "The answer will arrive in its own time"},
    {"zh": "笑一笑，一切都会好", "en": "Smile — all will be well"},
]


# ---------------------------------------------------------------------------
# Mode: ask
# ---------------------------------------------------------------------------

def select_index(question: str, seed: int) -> int:
    """Deterministically pick an answer index from the question and seed.

    The same (question, seed) always maps to the same index because we hash a
    stable string and reduce it modulo the number of answers.
    """
    key = question.strip() + "|" + str(seed)
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return int(digest, 16) % len(ANSWERS)


def mode_ask(obj: Dict[str, Any]) -> Dict[str, Any]:
    question = obj.get("question")
    if not isinstance(question, str) or question.strip() == "":
        raise BookError("BAD_INPUT", "Missing required non-empty 'question' (string).")

    seed = obj.get("seed", 0)
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise BookError("BAD_INPUT", "'seed' must be an integer.")

    lang = obj.get("lang", "both")
    if lang not in VALID_LANGS:
        raise BookError(
            "BAD_INPUT",
            f"'lang' must be one of: {', '.join(VALID_LANGS)}.",
        )

    index = select_index(question, seed)
    entry = ANSWERS[index]

    if lang == "both":
        answer: Any = {"zh": entry["zh"], "en": entry["en"]}
    else:
        answer = entry[lang]

    return {
        "question": question,
        "answer": answer,
        "index": index,
        "total_answers": len(ANSWERS),
        "seed": seed,
        "note": "For reflection/entertainment; not professional advice.",
    }


# ---------------------------------------------------------------------------
# Dispatch / envelope
# ---------------------------------------------------------------------------

DISPATCH = {
    "ask": mode_ask,
}


def run(obj: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(obj, dict):
        raise BookError("BAD_INPUT", "Input must be a single JSON object.")
    mode = obj.get("mode")
    if mode is None:
        raise BookError("BAD_INPUT", "Missing required field 'mode'.")
    if mode not in VALID_MODES:
        raise BookError(
            "UNKNOWN_MODE",
            f"Unknown mode '{mode}'. Expected one of: {', '.join(VALID_MODES)}.",
        )
    data = DISPATCH[mode](obj)
    return {
        "ok": True,
        "skill": SKILL_NAME,
        "version": SKILL_VERSION,
        "mode": mode,
        "data": data,
    }


def read_input(path: Optional[str]) -> Dict[str, Any]:
    if path:
        try:
            with open(path, "r", encoding="utf-8") as fh:
                raw = fh.read()
        except OSError as exc:
            raise BookError("BAD_INPUT", f"Could not read input file: {exc}")
    else:
        raw = sys.stdin.read()
    if raw.strip() == "":
        raise BookError("BAD_INPUT", "No input provided (empty stdin/file).")
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise BookError("BAD_INPUT", f"Input is not valid JSON: {exc}")


def emit_error(code: str, message: str) -> None:
    envelope = {
        "ok": False,
        "skill": SKILL_NAME,
        "version": SKILL_VERSION,
        "error": {"code": code, "message": message},
    }
    print(json.dumps(envelope, ensure_ascii=False))


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="book_of_answers.py",
        description="FinChip Studio book-of-answers: ask a question, receive one curated answer.",
    )
    parser.add_argument(
        "input",
        nargs="?",
        default=None,
        help="Path to a JSON input file. If omitted, the JSON object is read from stdin.",
    )
    try:
        args = parser.parse_args(argv)
        obj = read_input(args.input)
        result = run(obj)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except BookError as exc:
        emit_error(exc.code, exc.message)
        return 1
    except Exception as exc:  # noqa: BLE001 - never leak a traceback
        emit_error("INTERNAL", f"Unexpected error: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
