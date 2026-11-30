"""Finding and replacing whole statements in a Lua source file by their opening text."""

from __future__ import annotations

import re

_OPEN = {"{": "}", "(": ")"}


def _long_bracket(text: str, i: int) -> int | None:
    """If text[i:] opens a long bracket ([[ or [==[), the index just past its close."""
    m = re.match(r"\[(=*)\[", text[i:])
    if not m:
        return None
    close = "]" + m.group(1) + "]"
    end = text.find(close, i + len(m.group(0)))
    return len(text) if end < 0 else end + len(close)


def matching_close(text: str, start: int) -> int:
    """Index just past the bracket closing the one at text[start]."""
    opener = text[start]
    closer = _OPEN[opener]
    depth = 0
    i = start
    n = len(text)
    while i < n:
        c = text[i]
        if c == "-" and text.startswith("--", i):
            long_end = _long_bracket(text, i + 2)
            if long_end is not None:
                i = long_end
                continue
            nl = text.find("\n", i)
            i = n if nl < 0 else nl
            continue
        if c in "'\"":
            i += 1
            while i < n and text[i] != c:
                i += 2 if text[i] == "\\" else 1
            i += 1
            continue
        if c == "[":
            long_end = _long_bracket(text, i)
            if long_end is not None:
                i = long_end
                continue
        if c == opener:
            depth += 1
        elif c == closer:
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError(f"unbalanced {opener} at {start}")


def statement_span(text: str, pattern: str, start: int = 0) -> tuple[int, int] | None:
    """(start, end) of the first statement at a line start matching pattern.

    The pattern must end at the statement's opening bracket, e.g. r"upgrades\\s*=\\s*\\{".
    """
    m = re.compile(r"^[ \t]*" + pattern, re.M).search(text, start)
    if not m:
        return None
    open_at = m.end() - 1
    if text[open_at] not in _OPEN:
        raise ValueError(f"pattern {pattern!r} does not end at a bracket")
    end = matching_close(text, open_at)
    # Swallow a trailing ")" for `x:addGroups({ ... })`.
    while end < len(text) and text[end] in " \t)":
        end += 1
    return m.start(), end


def replace_statement(text: str, pattern: str, replacement: str) -> str:
    span = statement_span(text, pattern)
    if span is None:
        raise KeyError(pattern)
    return text[: span[0]] + replacement + text[span[1] :]


def remove_all_statements(text: str, pattern: str) -> tuple[str, int]:
    """Drops every statement matching pattern; returns the text and where the first was."""
    first = -1
    while True:
        span = statement_span(text, pattern)
        if span is None:
            return text, first
        if first < 0:
            first = span[0]
        text = text[: span[0]] + text[span[1] :]


def remove_lines(text: str, pattern: str) -> tuple[str, int]:
    """Drops every whole line matching pattern; returns the text and where the first was."""
    regex = re.compile(r"^[ \t]*" + pattern + r".*\n?", re.M)
    m = regex.search(text)
    first = m.start() if m else -1
    return regex.sub("", text), first


def remove_between(text: str, begin: str, end: str) -> str:
    """Drops the lines from the one containing begin through the one containing end."""
    b = text.find(begin)
    if b < 0:
        return text
    e = text.find(end, b)
    if e < 0:
        return text
    b = text.rfind("\n", 0, b) + 1
    e_nl = text.find("\n", e)
    return text[:b] + text[(len(text) if e_nl < 0 else e_nl + 1) :]
