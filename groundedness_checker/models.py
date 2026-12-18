from dataclasses import dataclass


@dataclass
class ClaimResult:
    claim: str
    verdict: str
    evidence: list[str]
    reason: str
