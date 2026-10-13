"""The sealed handoff: everything an answering model is allowed to know.

A reader prompt is built from this object and nothing else, so the source
document, the document's other questions and the reference answers cannot reach
the reader by accident. ``reuse_common.reader_prompt`` refuses any other type.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SealedHandoff:
    """One evaluation question and the note it must be answered from.

    ``mechanism`` names the policy that produced ``handoff_text``; the only value
    a reader treats specially is the closed-book reference, which carries no text.
    """
    qid: str
    question: str
    handoff_text: str
    mechanism: str
