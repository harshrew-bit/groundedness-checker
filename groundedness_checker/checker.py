"""Transparent, lexical groundedness checks with no external dependencies."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .models import ClaimResult


VERDICTS = {"SUPPORTED", "UNSUPPORTED", "PARTIALLY_SUPPORTED"}
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "in", "is", "it", "of", "on", "or", "that", "the", "their", "this",
    "to", "was", "were", "which", "with",
}
NEGATION_WORDS = {
    "cannot", "can't", "couldn't", "didn't", "doesn't", "isn't", "never",
    "no", "not", "won't", "without",
}
TOKEN_RE = re.compile(r"[a-z0-9]+(?:[.'-][a-z0-9]+)?", re.IGNORECASE)
NUMBER_RE = re.compile(
    r"(?P<currency>[$€£₹])?\s*(?P<number>\d+(?:,\d{3})*(?:\.\d+)?)"
    r"\s*(?P<percent>%|percent|percentage)?\s*"
    r"(?P<unit>users?|days?|hours?|minutes?|km|kilometers?|mb|gb|years?)?",
    re.IGNORECASE,
)


@dataclass
class DetailResult:
    text: str
    supported: bool
    evidence: str | None
    reason: str


def split_sentences(text: str) -> list[str]:
    """Split ordinary prose into non-empty sentence-level claims."""
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+|[\r\n]+", text) if part.strip()]


def split_details(sentence: str) -> list[str]:
    """Make a deliberately lightweight split for partial-support detection."""
    pieces = re.split(r"\s+(?:and|but|while)\s+|[,;]", sentence, flags=re.IGNORECASE)
    return [piece.strip(" .") for piece in pieces if piece.strip(" .")]


def tokens(text: str) -> set[str]:
    normalized_text = text.replace("%", " percent")
    return {
        token.lower()
        for token in TOKEN_RE.findall(normalized_text)
        if token.lower() not in STOP_WORDS
    }


def has_negation(text: str) -> bool:
    return bool(set(tokens(text)) & NEGATION_WORDS)


def numeric_facts(text: str) -> list[tuple[str, str, str, str]]:
    facts = []
    for match in NUMBER_RE.finditer(text):
        number = match.group("number").replace(",", "")
        currency = match.group("currency") or ""
        percent = "percent" if match.group("percent") else ""
        unit = (match.group("unit") or "").lower()
        facts.append((number, currency, percent, unit))
    return facts


def best_evidence(detail: str, reference_sentences: list[str]) -> tuple[str | None, float]:
    detail_tokens = tokens(detail)
    if not detail_tokens:
        return None, 0.0

    best_sentence = None
    best_score = 0.0
    for sentence in reference_sentences:
        evidence_tokens = tokens(sentence)
        score = len(detail_tokens & evidence_tokens) / len(detail_tokens)
        if score > best_score:
            best_sentence, best_score = sentence, score
    return best_sentence, best_score


def evaluate_detail(detail: str, reference_sentences: list[str]) -> DetailResult:
    evidence, score = best_evidence(detail, reference_sentences)
    if evidence is None:
        return DetailResult(detail, False, None, "No reference evidence was found.")

    detail_tokens = tokens(detail)
    evidence_tokens = tokens(evidence)

    # These checks deliberately happen before lexical support is considered.
    if has_negation(detail) != has_negation(evidence):
        return DetailResult(detail, False, evidence, "The claim and evidence have different negation polarity.")

    claim_numbers = numeric_facts(detail)
    evidence_numbers = numeric_facts(evidence)
    if claim_numbers and not all(number in evidence_numbers for number in claim_numbers):
        return DetailResult(detail, False, evidence, "Numeric, date, percentage, currency, or unit values do not match.")

    # Requiring all meaningful claim tokens prevents shared words such as
    # 'service' and 'supports' from proving Hindi when evidence says English.
    if detail_tokens <= evidence_tokens or score >= 0.8:
        return DetailResult(detail, True, evidence, "The claim has sufficient lexical overlap with the evidence.")

    if score > 0:
        return DetailResult(detail, False, evidence, "The closest evidence shares words but does not establish every detail.")
    return DetailResult(detail, False, None, "No sufficiently relevant evidence was found.")


def check_answer(reference: str, answer: str) -> list[ClaimResult]:
    """Return one transparent result for each sentence-level claim."""
    claims = split_sentences(answer)
    reference_sentences = split_sentences(reference)
    results: list[ClaimResult] = []

    for claim in claims:
        details = [evaluate_detail(detail, reference_sentences) for detail in split_details(claim)]
        supported = [detail for detail in details if detail.supported]
        unsupported = [detail for detail in details if not detail.supported]
        evidence = list(dict.fromkeys(detail.evidence for detail in details if detail.evidence))

        if supported and unsupported:
            verdict = "PARTIALLY_SUPPORTED"
            reason = (
                f"{len(supported)} factual detail(s) have matching evidence, but "
                f"{len(unsupported)} detail(s) are unsupported or conflict with it."
            )
        elif supported:
            verdict = "SUPPORTED"
            reason = "All identifiable factual details have matching evidence, with no detected negation or value mismatch."
        else:
            verdict = "UNSUPPORTED"
            reason = "; ".join(dict.fromkeys(detail.reason for detail in details))

        assert verdict in VERDICTS
        results.append(ClaimResult(claim=claim, verdict=verdict, evidence=evidence, reason=reason))

    return results
