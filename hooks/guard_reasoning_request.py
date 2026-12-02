#!/usr/bin/env python3
"""A subagent or workflow brief that asks the model to show its reasoning, for guard_lessons' opt-in
`reasoning-request` rule.

Usage: text = guard_reasoning_request.problem(tool_name, tool_input)   # None, or the refusal text
Never raises: any error passes the call.
A brief that asks a model to write out its reasoning or thinking can end the run in a model safeguard stop. A review
needs findings only. Judged: the "prompt" of an Agent or Task call and the inline "script" of a Workflow call,
refused when they hold one of "show", "explain", "share", "include", "give", "write out", "write down", "spell out",
"output", "print", "reveal", "detail", "describe" or "walk me through" before "your reasoning" (also "thinking",
"thought process" and "the model's reasoning"), or "show reasoning", "think step by step", "reason step by step",
"step-by-step reasoning" or "chain of thought" (any case, hyphens too). A phrase negated earlier in its clause
("do not show your reasoning"; a clause ends at . , ; : ! ? or a line end), or written in quotes, passes; so do "its
reasoning", "the reasoning" and "your thoughts" (an ADR or a request for opinions); "work step by step", a runbook
heading and a step-by-step trace pass too. Negation is looked for at most 300 characters back; "no-" (no-op) is not
one; a closing quote may follow trailing punctuation.
Not seen: a Workflow given by scriptPath (the file is not read), a request split by markup or worded otherwise.
Only the first 200000 characters are read. Standard library only.
"""
import re

TOOLS = {"Agent": "prompt", "Task": "prompt", "Workflow": "script"}
MAX_CHARS = 200_000
LOOK_BACK = 300  # characters searched for a negation before a phrase, inside its clause
OWNER = r"(?:your\s+|the\s+model's\s+)(?:own\s+|full\s+|internal\s+)?"
SUBJECT = r"(?:reasoning|thinking|thought\s+process)"
VERBS = (r"show|explain|share|include|give|write\s+(?:out|down)|spell\s+out|output|print|reveal|detail|describe"
         r"|walk\s+(?:me\s+|us\s+)?through")
PHRASES = re.compile(
    r"\b(?:" + VERBS + r")\s+(?:me\s+|us\s+)?" + OWNER + SUBJECT + r"\b"
    r"|\bshow\s+" + SUBJECT + r"\b"
    r"|\b(?:think|reason)(?:\s+(?:it|this|that)\s+through)?\s+step[\s-]+by[\s-]+step\b"
    r"|\bstep[\s-]+by[\s-]+step\s+(?:reasoning|thinking)\b"
    r"|\bchain[\s-]+of[\s-]+thoughts?\b", re.I)
NEGATION = re.compile(r"\b(?:not|never|no(?!-)|without|avoid|nor|forbid(?:s|den)?)\b|n't\b", re.I)
CLAUSE_ENDS = ".,;:!?\n"
QUOTES = "'\"`\u2018\u2019\u201c\u201d"
TRAILING = ".,;:!?"
REASON = ("this {tool} brief asks the model to show its reasoning (\"{phrase}\"); such a request can end the run in "
          "a model safeguard stop. Ask for findings only (severity, file:line, issue, fix) and do not ask for the "
          "reviewer's reasoning or thinking.")


def negated(text, start):
    """Whether a negation word stands before start in the same clause (at most LOOK_BACK characters back)."""
    floor = max(0, start - LOOK_BACK)
    clause_start = max(text.rfind(mark, floor, start) for mark in CLAUSE_ENDS) + 1
    return bool(NEGATION.search(text, max(floor, clause_start), start))


def quoted(text, start, end):
    """Whether the phrase sits inside quotes, a closing quote allowed after trailing punctuation."""
    while end < len(text) and text[end] in TRAILING:
        end += 1
    return 0 < start and end < len(text) and text[start - 1] in QUOTES and text[end] in QUOTES


def problem(tool_name, tool_input):
    try:
        key = TOOLS.get(tool_name)
        text = tool_input.get(key) if key and isinstance(tool_input, dict) else None
        if not isinstance(text, str):
            return None
        text = text[:MAX_CHARS]
        for match in PHRASES.finditer(text):
            if not negated(text, match.start()) and not quoted(text, match.start(), match.end()):
                return REASON.format(tool=tool_name, phrase=" ".join(match.group(0).split()))
    except Exception:  # this check must never stop a call it cannot judge
        return None
    return None
