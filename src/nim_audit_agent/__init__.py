"""NIM Audit Agent - AI-powered container auditing.

Architecture:
1. Tools extract facts (deterministic, no LLM)
2. Agent reasons over facts (LLM interprets + decides)
3. Output is decisions + recommendations
"""

__version__ = "0.1.0"

from nim_audit_agent.agent import NimAuditAgent
from nim_audit_agent.facts import Fact, FactCollection, FactCategory, FactSeverity
from nim_audit_agent.rubric import RiskRubric, RiskLevel, RiskAssessment

__all__ = [
    "NimAuditAgent",
    "Fact",
    "FactCollection",
    "FactCategory",
    "FactSeverity",
    "RiskRubric",
    "RiskLevel",
    "RiskAssessment",
]
