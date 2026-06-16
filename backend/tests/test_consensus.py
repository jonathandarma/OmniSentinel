from omnisentinel.consensus import ConsensusEngine
from omnisentinel.models import AgentFinding, AgentRole


def test_consensus_resolves_agent_findings() -> None:
    findings = [
        AgentFinding(
            agent=AgentRole.DETECTION,
            summary="Abnormal network activity detected",
            risk_score=0.8,
            confidence=0.9,
            recommended_actions=["Isolate affected server"],
            rationale="Multiple indicators match ransomware behavior.",
        ),
        AgentFinding(
            agent=AgentRole.RESOURCE,
            summary="Backup infrastructure required",
            risk_score=0.7,
            confidence=0.8,
            recommended_actions=["Reserve backup infrastructure"],
            rationale="Recovery needs clean backup capacity.",
        ),
    ]

    result = ConsensusEngine().resolve(findings)

    assert result.agreement_score > 0.9
    assert result.majority_risk_score == 0.75
    assert "Isolate affected server" in result.final_recommendation

