"""LLM synthesis and deterministic citation verification exports."""

from gst_copilot.llm.client import GeminiSynthesisClient, SynthesisResult
from gst_copilot.llm.verifier import (
    ClaimDraft,
    VerifiedAnswer,
    VerifiedClaim,
    verify_claims_against_clauses,
)

__all__ = [
    "ClaimDraft",
    "GeminiSynthesisClient",
    "SynthesisResult",
    "VerifiedAnswer",
    "VerifiedClaim",
    "verify_claims_against_clauses",
]
