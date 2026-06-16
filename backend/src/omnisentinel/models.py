from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class CrisisType(StrEnum):
    CYBERATTACK = "cyberattack"
    INFRASTRUCTURE = "infrastructure_failure"
    NATURAL_DISASTER = "natural_disaster"
    SUPPLY_CHAIN = "supply_chain_disruption"
    PUBLIC_HEALTH = "public_health_crisis"
    PUBLIC_SECURITY = "public_security_threat"
    UNKNOWN = "unknown"


class Modality(StrEnum):
    DOCUMENT = "document"
    IMAGE = "image"
    LOG = "log"
    TEXT = "text"


class ApprovalStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CHANGES_REQUESTED = "changes_requested"


class Evidence(BaseModel):
    source: str
    modality: Modality
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class IncidentCreate(BaseModel):
    title: str
    description: str
    crisis_type: CrisisType = CrisisType.UNKNOWN
    evidence: list[Evidence] = Field(default_factory=list)


class Incident(IncidentCreate):
    id: str = Field(default_factory=lambda: str(uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    approval_status: ApprovalStatus = ApprovalStatus.PENDING


class AgentRole(StrEnum):
    DETECTION = "detection"
    INTELLIGENCE = "intelligence"
    FORECAST = "forecast"
    SIMULATION = "simulation"
    RESOURCE = "resource"
    COMMUNICATION = "communication"
    DECISION = "decision"


class AgentFinding(BaseModel):
    agent: AgentRole
    summary: str
    risk_score: float = Field(ge=0, le=1)
    confidence: float = Field(ge=0, le=1)
    recommended_actions: list[str]
    evidence_refs: list[str] = Field(default_factory=list)
    rationale: str


class ConsensusResult(BaseModel):
    agreement_score: float = Field(ge=0, le=1)
    conflicts: list[str]
    resolved_conflicts: list[str]
    majority_risk_score: float = Field(ge=0, le=1)
    final_recommendation: str


class Decision(BaseModel):
    incident_id: str
    risk_level: str
    confidence: float = Field(ge=0, le=1)
    impact_estimate: str
    recommended_actions: list[str]
    executive_summary: str
    explanation: str
    agent_findings: list[AgentFinding]
    consensus: ConsensusResult
    requires_human_approval: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ApprovalRequest(BaseModel):
    status: ApprovalStatus
    reviewer: str
    notes: str = ""


class ReasoningEvent(BaseModel):
    incident_id: str
    type: str
    message: str
    agent: AgentRole | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

