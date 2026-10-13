"""The writer prompts: one minimal pair, with and without a word budget.

The study manipulates exactly one thing: whether the writer is shown the question
the next agent must answer. System prompt, instruction, source presentation and
separators are shared byte for byte between the two arms; the query-aware prompt
adds one question line and nothing else.

That pair carries no length constraint, so on its own it cannot separate "the
query-aware writer allocated the channel differently" from "the query-aware
writer simply sent fewer words". This module therefore defines two prompt
families:

``exp5_uncapped``   The pair as it is. Used only to measure what each arm writes
                    when nothing constrains it.
``exp5_cap_only``   The pair plus ONE clause, appended identically to both arms:
                    a hard maximum and nothing else.

The clause is a maximum, not a target. There is no floor, no fill ratio and no
instruction to use the available space, because a writer that stops early is
the phenomenon under measurement rather than an error to correct.

The system prompt, the summary instruction and the question line come unchanged
from this project's earlier paired-question experiment ("Experiment 5", hence the
family names). ``base_prompt_hash`` covers exactly those three strings, every run
manifest records it, and ``tests/selftest_exp5_prompts.py`` pins both the hash and
the rendered prompts, so the wording cannot drift without a selftest failing.
"""

from __future__ import annotations

import hashlib

FAMILY_UNCAPPED = "exp5_uncapped"
FAMILY_CAP_ONLY = "exp5_cap_only"

# Identical for both arms and both mechanisms.
SYSTEM_PROMPT = (
    "You are a research handoff agent. Preserve every fact needed to answer the question. "
    "Your output will replace your entire input for the next agent, so omitted information is lost."
)

# The summary instruction. Both arms carry it, including the generic arm, which is
# shown no question: the question line below stays the only arm-level difference.
SUMMARY_TASK = (
    "Write concise prose research notes that preserve all evidence needed to answer the question. "
    "Do not answer the question directly and do not add unsupported facts."
)

# The one line the query-aware prompt adds, between the source and the instruction.
QUESTION_PREFIX = "\n\nQuestion the final agent must answer: "

# The one clause the capped family adds, after the instruction.
CAP_CLAUSE = " Your handoff message must contain at most {cap} words."

# Sentence selection needs an instruction of its own. It is held constant across
# the two selection arms, which keeps the question line the only arm-level
# difference there too, and it carries no fill wording: the packer stops at the
# cap, so asking for "enough candidates to fill the budget" would reintroduce
# exactly the pressure this protocol removes.
SELECTION_TASK = (
    "Select complete source sentences. Return only a JSON array of integer sentence IDs, "
    "ranked by selection priority. The receiver will see their exact text in source order, "
    "not the IDs. Never invent an ID or repeat one.")

MECHANISMS = ("generation", "selection")


def system_prompt() -> str:
    """The system prompt, identical for both arms."""
    return SYSTEM_PROMPT


def question_marker(question: str) -> str:
    """The exact substring that the conditioned prompt adds and generic omits."""
    return f"{QUESTION_PREFIX}{question}"


def cap_clause(cap: int | None) -> str:
    return "" if cap is None else CAP_CLAUSE.format(cap=int(cap))


def render_units(view) -> str:
    """The numbered-unit source block a selector needs to return IDs."""
    return "\n".join(f"[{u.index}] ({u.words} words) {u.text}" for u in view.units)


def user_prompt(source_text: str, question: str | None = None,
                cap: int | None = None, mechanism: str = "generation") -> str:
    """The writer's user message, optionally plus the cap clause.

    ``question is None`` is the generic arm. Passing ``cap`` switches the
    family from ``exp5_uncapped`` to ``exp5_cap_only`` and changes nothing else.
    ``mechanism="generation"`` shows the whole document as one passage, ``[P1]``;
    ``mechanism="selection"`` keeps the same shape and question line and swaps
    the source rendering (numbered sentences from ``render_units``) and the task
    instruction, both constant across arms.
    """
    if mechanism not in MECHANISMS:
        raise ValueError(f"unknown mechanism {mechanism!r}")
    if mechanism == "generation":
        material = f"Source material:\n[P1] {source_text}"
        instruction = SUMMARY_TASK + cap_clause(cap)
    else:
        material = f"Source material:\n{source_text}"
        instruction = SELECTION_TASK + cap_clause(cap)
    if question is None:
        return f"{material}\n\n{instruction}"
    return f"{material}{question_marker(question)}\n\n{instruction}"


def assert_minimal_pair(source_text: str, question: str, cap: int | None = None,
                        mechanism: str = "generation") -> None:
    """Runtime guard: the arms may differ only by the question line.

    Called on every message this pipeline writes, not only in the selftest, so
    a future edit to the instruction or the cap clause cannot quietly turn the
    manipulation into two differently worded objectives.
    """
    conditioned = user_prompt(source_text, question, cap, mechanism)
    generic = user_prompt(source_text, None, cap, mechanism)
    if conditioned.replace(question_marker(question), "") != generic:
        raise AssertionError(
            f"{mechanism}: conditioned prompt minus the question "
            "line is not byte-identical to the generic prompt")
    if question and question in generic:
        raise AssertionError(f"{mechanism}: generic prompt leaks the question")
    if cap is not None:
        uncapped_c = user_prompt(source_text, question, None, mechanism)
        uncapped_g = user_prompt(source_text, None, None, mechanism)
        clause = cap_clause(cap)
        if conditioned != uncapped_c + clause or generic != uncapped_g + clause:
            raise AssertionError(
                f"{mechanism}: capped prompt is not the uncapped prompt plus "
                "the identical cap clause")


def family(cap: int | None) -> str:
    return FAMILY_UNCAPPED if cap is None else FAMILY_CAP_ONLY


def base_prompt_hash() -> str:
    """Hash of the strings both families share, cap excluded."""
    payload = "\x00".join([SYSTEM_PROMPT, SUMMARY_TASK, QUESTION_PREFIX])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def template_hash(cap: int | None, mechanism: str = "generation") -> str:
    """Hash of the full rendered template, including the cap clause."""
    task = SUMMARY_TASK if mechanism == "generation" else SELECTION_TASK
    payload = "\x00".join([family(cap), mechanism, SYSTEM_PROMPT, task,
                           QUESTION_PREFIX, cap_clause(cap)])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def conversation(source_text: str, question: str | None = None, cap: int | None = None,
                 mechanism: str = "generation") -> list[dict]:
    """The full message list handed to the writer."""
    if question is not None:
        assert_minimal_pair(source_text, question, cap, mechanism)
    return [{"role": "system", "content": system_prompt()},
            {"role": "user", "content": user_prompt(source_text, question, cap, mechanism)}]
