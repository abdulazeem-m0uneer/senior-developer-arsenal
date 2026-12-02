#!/usr/bin/env python3
"""A subagent or workflow brief that asks the model to show its reasoning, for guard_lessons' opt-in
`reasoning-request` rule.

Usage: text = guard_reasoning_request.problem(tool_name, tool_input)   # None, or the refusal text
Never raises: any error passes the call.
A brief that asks a model to write out its reasoning or thinking can end the run in a model safeguard stop. A review
needs findings only. Judged: the "prompt" of an Agent or Task call and the inline "script" of a Workflow call. They
are refused when they ask the model to show, explain, share, include, give, write out or walk through its reasoning,
thinking or thought process, to think or reason step by step, or for a chain of thought (any case; "step-by-step" and
"chain-of-thought" too).
Passes:
- a phrase negated earlier in its own clause (not, n't, never, no, without, avoid, nor, forbid); a clause ends at
  . ; : ! ? or a line end;
- a phrase written in quotes or backticks, which mentions it rather than asks for it;
- "step-by-step" that is not about thinking or reasoning, such as a runbook heading or a step-by-step trace.
Not seen: a Workflow given by scriptPath (the file is not read), a request split by markup or worded otherwise.
Only the first 200000 characters are read. Standard library only.
"""
import re

TOOLS = {"Agent": "prompt", "Task": "prompt", "Workflow": "script"}
MAX_CHARS = 200_000
OWNER = r"(?:your|its)\s+(?:own\s+|full\s+|internal\s+)?"
SUBJECT = r"(?:reasoning|thinking|thought\s+process|thoughts)"
PHRASES = re.compile(
    r"\b(?:show|explain|share|include|give|write\s+out|spell\s+out|output|print|reveal|detail|describe|walk\s+"
    r"(?:me\s+|us\s+)?through)\s+(?:me\s+|us\s+)?" + OWNER + SUBJECT + r"\b"
    r"|\b(?:think|reason|work)(?:\s+(?:it|this|that)\s+through)?\s+step[\s-]+by[\s-]+step\b"
    r"|\bchain[\s-]+of[\s-]+thoughts?\b", re.I)
NEGATION = re.compile(r"\b(?:not|never|no|without|avoid|nor|forbid(?:s|den)?)\b|n't\b", re.I)
CLAUSE_END = re.compile(r"[.;:!?\n]")
QUOTES = "'\"`‘’“”"
REASON = ("this {tool} brief asks the model to show its reasoning (\"{phrase}\"); such a request can end the run in "
          "a model safeguard stop. Ask for findings only (severity, file:line, issue, fix) and do not ask for the "
          "reviewer's reasoning or thinking.")


def negated(text, start):
    """Whether a negation word stands before start in the same clause."""
    clause = CLAUSE_END.split(text[:start])[-1]
    return bool(NEGATION.search(clause))


def quoted(text, start, end):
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
