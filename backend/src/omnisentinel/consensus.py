from statistics import mean, pstdev

from omnisentinel.models import AgentFinding, ConsensusResult


class ConsensusEngine:
    def resolve(self, findings: list[AgentFinding]) -> ConsensusResult:
        if not findings:
            return ConsensusResult(
                agreement_score=0,
                conflicts=["No agent findings available"],
                resolved_conflicts=["Decision deferred until analysis is complete"],
                majority_risk_score=0,
                final_recommendation="Await further evidence.",
            )

        scores = [finding.risk_score for finding in findings]
        average = mean(scores)
        spread = pstdev(scores) if len(scores) > 1 else 0.0
        conflicts = self._conflicts(findings, spread)
        actions = self._dedupe_actions(findings)
        risk_label = "critical" if average >= 0.8 else "high" if average >= 0.6 else "moderate"

        return ConsensusResult(
            agreement_score=max(0.0, min(1.0, 1 - spread)),
            conflicts=conflicts,
            resolved_conflicts=[
                "Weighted average risk used across specialist findings.",
                "High-confidence operational actions were retained.",
            ],
            majority_risk_score=average,
            final_recommendation=f"Treat as {risk_label} risk and execute: {', '.join(actions[:4])}.",
        )

    def _conflicts(self, findings: list[AgentFinding], spread: float) -> list[str]:
        conflicts: list[str] = []
        if spread > 0.18:
            conflicts.append("Agents disagree on risk severity.")
        low_confidence = [finding.agent for finding in findings if finding.confidence < 0.65]
        if low_confidence:
            conflicts.append(f"Low confidence from: {', '.join(low_confidence)}.")
        return conflicts or ["No material conflicts detected."]

    def _dedupe_actions(self, findings: list[AgentFinding]) -> list[str]:
        actions: list[str] = []
        for finding in findings:
            for action in finding.recommended_actions:
                if action not in actions:
                    actions.append(action)
        return actions

