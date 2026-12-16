"""Shared JSONC comment-stripping utility (SSoT)."""

import json
from pathlib import Path
from typing import Any


def strip_jsonc_comments(text: str) -> str:
    result = []
    i = 0
    in_string = False
    escape_next = False
    while i < len(text):
        ch = text[i]
        if escape_next:
            result.append(ch)
            escape_next = False
            i += 1
            continue
        if ch == "\\" and in_string:
            escape_next = True
            result.append(ch)
            i += 1
            continue
        if ch == '"' and not escape_next:
            in_string = not in_string
            result.append(ch)
            i += 1
            continue
        if not in_string:
            if ch == "/" and i + 1 < len(text) and text[i + 1] == "/":
                while i < len(text) and text[i] != "\n":
                    i += 1
                continue
            if ch == "/" and i + 1 < len(text) and text[i + 1] == "*":
                i += 2
                while i + 1 < len(text) and not (text[i] == "*" and text[i + 1] == "/"):
                    i += 1
                i += 2
                continue
        result.append(ch)
        i += 1
    return "".join(result)


def load_jsonc(path: Path) -> dict[Any, Any]:
    return json.loads(strip_jsonc_comments(path.read_text(encoding="utf-8-sig")))
