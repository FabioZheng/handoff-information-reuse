"""Offline proof that the writer prompts are one minimal pair plus one clause.

Five checks, no API key and no model:

1. Provenance. The rendered prompts equal the text written out below, and the
   prompt hashes equal the values every stored run records in its manifest
   (``base_prompt_hash``, ``template_hashes``). If anyone edits the system
   prompt, the instruction, the question line or the cap clause, this fails.
2. ``exp5_uncapped`` is a minimal pair: conditioned minus the question line is
   byte-identical to generic, and generic does not contain the question.
3. ``exp5_cap_only`` is a minimal pair under the same test, at every budget.
4. ``exp5_cap_only`` is ``exp5_uncapped`` plus the identical cap clause in both
   arms, and the clause carries no floor, target or fill wording.
5. The selection instruction is constant across arms and carries no fill cue.

Writes the prompt diffs to ``results/exp5_prompt_family/PROMPT_DIFFS.txt``
(untracked).

    python tests/selftest_exp5_prompts.py
"""

from __future__ import annotations

import difflib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src" / d) for d in ('', 'analysis')]

import exp5_prompts as ep  # noqa: E402

SOURCE = ("Marie Curie conducted pioneering research on radioactivity in Paris. "
          "She was awarded the Nobel Prize in Physics in 1903 and in Chemistry in 1911. "
          "Her husband Pierre Curie shared the 1903 prize with her and with Henri Becquerel.")
QUESTION_A = "In which year did Marie Curie win the Nobel Prize in Chemistry?"
QUESTION_B = "Who shared the 1903 prize?"
BUDGETS = (32, 64, 96, 128, 192, 256)

# The prompts, written out independently of the module under test.
INSTRUCTION = ("Write concise prose research notes that preserve all evidence needed to answer the "
               "question. Do not answer the question directly and do not add unsupported facts.")
EXPECTED_SYSTEM = ("You are a research handoff agent. Preserve every fact needed to answer the question. "
                   "Your output will replace your entire input for the next agent, so omitted "
                   "information is lost.")
EXPECTED_GENERIC = f"Source material:\n[P1] {SOURCE}\n\n{INSTRUCTION}"
EXPECTED_CONDITIONED = (f"Source material:\n[P1] {SOURCE}\n\n"
                        f"Question the final agent must answer: {QUESTION_A}\n\n{INSTRUCTION}")

# What the stored runs record. base_prompt_hash covers the system prompt, the
# summary instruction and the question line; a template hash adds the family,
# the mechanism and the cap clause. The budgets are the six of the main run.
BASE_PROMPT_SHA256 = "183036dfdbff0136214eccdb52462479554e04b88f4074a20ce2624860df9b2c"
TEMPLATE_SHA256 = {
    ("generation", None): "c692eec6e1371c65dfdfe18baf0c8b6bbd2aea71adb9e809732b528feef5fa8d",
    ("generation", 96): "90963514ccb66aa6d746837d79dfa1e56b6a31a9eb7d7dd5b5505c820cd095e6",
    ("generation", 120): "d009b92706ac291d647bcf0a9b7592c884b3031dc576ad8d1035727ce07c787a",
    ("generation", 144): "f673ea636c1e29afeb6d9a66522c1139171800e90ddc4e8180c9077dc670dd2c",
    ("generation", 176): "fc56702050daf809027f9be3ac4d30c0c70e752e3ce67a5a10fb074f70e77216",
    ("generation", 208): "b9ffc2a0aae8c00ec9e615e73f429d8efc56b8d04bf784c5b9beb95d554604bd",
    ("generation", 256): "8ca35884cda0f54624cece6056e37ba597ca3b879d70ecda2821d2838fb503f1",
    ("selection", None): "bf48e35bd6ee4a0bb02e514fb948dcf09ad9063ba94f552d181e24e60ed39c56",
    ("selection", 96): "7e824660111086d8d7fa18efed79a00402ea4d86539b8c4519eb70e362e1bc5e",
    ("selection", 120): "d6fdc16f8657828b8d25ea820d6e13dfab1e8a3bb09637460b69f4fee3f0cf8a",
    ("selection", 144): "03608ddec737cbadd9f8425c50ba692a6e313363b587aac03d146b4d856e0e79",
    ("selection", 176): "4614c661d567867da5aa30bf036f3095011bc0ea1b70473cbb4776213c42f6c2",
    ("selection", 208): "6661258d858c66735c3a6ebc8166cce764efb86cf0c9e60920481d78f2062cf0",
    ("selection", 256): "88b9b7687e71ab93af3310e0a07f345d3906f9b3833a66dd5030cc5c9ede5b2a",
}

# Wording that would turn a maximum into a target, a floor or an invitation to
# expand. None of it may appear in the clause this module adds.
FORBIDDEN = ("at least", "minimum", "aim for", "approximately", "about ",
             "target", "use the space", "use the available", "fill",
             "as close", "neither much", "fewer words", "stop when")


def check_provenance() -> None:
    assert ep.system_prompt() == EXPECTED_SYSTEM, "system prompt drifted"
    for arm, question, expected in (("conditioned", QUESTION_A, EXPECTED_CONDITIONED),
                                    ("generic", None, EXPECTED_GENERIC)):
        rebuilt = ep.user_prompt(SOURCE, question, None)
        if expected != rebuilt:
            diff = "\n".join(difflib.unified_diff(
                expected.splitlines(), rebuilt.splitlines(),
                "expected", "exp5_prompts", lineterm=""))
            raise AssertionError(f"{arm} prompt drifted:\n{diff}")
    if ep.base_prompt_hash() != BASE_PROMPT_SHA256:
        raise AssertionError("base prompt hash differs from the one the stored runs record")
    for (mechanism, cap), expected in TEMPLATE_SHA256.items():
        if ep.template_hash(cap, mechanism) != expected:
            raise AssertionError(f"{mechanism} template at cap {cap} differs from the stored runs")
    print("1. provenance: both arms match the written-out prompt, and the base and "
          f"{len(TEMPLATE_SHA256)} template hashes match the stored runs")


def check_minimal_pair(cap: int | None, mechanism: str = "generation") -> None:
    ep.assert_minimal_pair(SOURCE, QUESTION_A, cap, mechanism)
    conditioned = ep.user_prompt(SOURCE, QUESTION_A, cap, mechanism)
    generic = ep.user_prompt(SOURCE, None, cap, mechanism)
    removed = conditioned.replace(ep.question_marker(QUESTION_A), "")
    assert removed == generic
    assert QUESTION_A not in generic and QUESTION_B not in generic


def check_cap_clause() -> None:
    for cap in BUDGETS:
        clause = ep.cap_clause(cap)
        lowered = clause.lower()
        for bad in FORBIDDEN:
            if bad in lowered:
                raise AssertionError(f"cap clause contains {bad!r}: {clause!r}")
        if str(cap) not in clause or "most" not in lowered:
            raise AssertionError(f"cap clause is not a maximum: {clause!r}")
        for mechanism in ep.MECHANISMS:
            for question in (QUESTION_A, None):
                uncapped = ep.user_prompt(SOURCE, question, None, mechanism)
                capped = ep.user_prompt(SOURCE, question, cap, mechanism)
                if capped != uncapped + clause:
                    raise AssertionError(
                        f"{mechanism}: capped prompt is not uncapped + clause")
    print(f"4. cap clause: maximum only, identical in both arms and both "
          f"mechanisms, {len(BUDGETS)} budgets")


def check_selection_task() -> None:
    """The selector instruction is constant across arms and carries no fill cue."""
    lowered = ep.SELECTION_TASK.lower()
    for bad in FORBIDDEN:
        if bad in lowered:
            raise AssertionError(f"selection task contains {bad!r}")
    if QUESTION_A in ep.SELECTION_TASK or "question" in lowered:
        raise AssertionError("selection task refers to a question on its own")
    print("5. selection task: no fill wording, no question reference")


def _diff(label: str, left_name: str, left: str, right_name: str, right: str) -> str:
    lines = list(difflib.unified_diff(left.splitlines(), right.splitlines(),
                                      left_name, right_name, lineterm=""))
    body = "\n".join(lines) if lines else "(identical)"
    return f"===== {label} =====\n{body}\n"


def write_diffs() -> Path:
    cap = BUDGETS[2]
    out = ROOT / "results" / "exp5_prompt_family" / "PROMPT_DIFFS.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    blocks = [
        "Only the question line may differ within a family.",
        "Only the identical maximum-word clause may differ between families.",
        f"base prompt sha256   {ep.base_prompt_hash()}",
        f"uncapped template    {ep.template_hash(None)}",
        f"cap-only template    {ep.template_hash(cap)}",
        "",
        _diff("exp5_uncapped: generic vs conditioned",
              "generic", ep.user_prompt(SOURCE, None, None),
              "conditioned", ep.user_prompt(SOURCE, QUESTION_A, None)),
        _diff(f"exp5_cap_only (cap={cap}): generic vs conditioned",
              "generic", ep.user_prompt(SOURCE, None, cap),
              "conditioned", ep.user_prompt(SOURCE, QUESTION_A, cap)),
        _diff(f"conditioned: exp5_uncapped vs exp5_cap_only (cap={cap})",
              "uncapped", ep.user_prompt(SOURCE, QUESTION_A, None),
              "cap_only", ep.user_prompt(SOURCE, QUESTION_A, cap)),
        _diff(f"generic: exp5_uncapped vs exp5_cap_only (cap={cap})",
              "uncapped", ep.user_prompt(SOURCE, None, None),
              "cap_only", ep.user_prompt(SOURCE, None, cap)),
        _diff(f"selection, exp5_cap_only (cap={cap}): generic vs conditioned",
              "generic", ep.user_prompt(SOURCE, None, cap, "selection"),
              "conditioned", ep.user_prompt(SOURCE, QUESTION_A, cap, "selection")),
        "===== rendered conditioned prompt, cap_only =====",
        f"[system]\n{ep.system_prompt()}\n\n[user]\n{ep.user_prompt(SOURCE, QUESTION_A, cap)}\n",
        "===== rendered generic prompt, cap_only =====",
        f"[system]\n{ep.system_prompt()}\n\n[user]\n{ep.user_prompt(SOURCE, None, cap)}\n",
    ]
    out.write_text("\n".join(blocks), encoding="utf-8")
    return out


def main() -> int:
    check_provenance()
    for mechanism in ep.MECHANISMS:
        check_minimal_pair(None, mechanism)
    print("2. exp5_uncapped: minimal pair holds for both mechanisms")
    for mechanism in ep.MECHANISMS:
        for cap in BUDGETS:
            check_minimal_pair(cap, mechanism)
    print(f"3. exp5_cap_only: minimal pair holds at all {len(BUDGETS)} budgets, "
          "both mechanisms")
    check_cap_clause()
    check_selection_task()
    path = write_diffs()
    print(f"\nbase prompt sha256 {ep.base_prompt_hash()[:16]}")
    print(f"uncapped template  {ep.template_hash(None)[:16]}")
    print(f"cap-only template  {ep.template_hash(BUDGETS[2])[:16]}")
    print(f"diffs written to   {path.relative_to(ROOT)}")
    print("\nALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
