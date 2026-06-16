import asyncio

from omnisentinel.agents import (
    CommunicationAgent,
    DetectionAgent,
    ForecastAgent,
    IntelligenceAgent,
    ResourceAgent,
    SimulationAgent,
)
from omnisentinel.consensus import ConsensusEngine
from omnisentinel.event_bus import EventBus
from omnisentinel.memory import SharedAgentMemory
from omnisentinel.models import AgentFinding, AgentRole, Decision, Incident, ReasoningEvent


class TaskAssigner:
    def choose_agents(self, incident: Incident) -> list[type]:
        selected: list[type] = [DetectionAgent, IntelligenceAgent, CommunicationAgent]
        text = f"{incident.title} {incident.description}".lower()
        if any(term in text for term in ["spread", "forecast", "rain", "ransomware", "traffic"]):
            selected.append(ForecastAgent)
        if any(term in text for term in ["strategy", "isolate", "backup", "evacuation", "closed"]):
            selected.append(SimulationAgent)
        if any(term in text for term in ["staff", "hospital", "server", "vehicle", "logistic"]):
            selected.append(ResourceAgent)
        return selected


class OmniSentinelOrchestrator:
    def __init__(self, llm, memory: SharedAgentMemory, event_bus: EventBus) -> None:
        self.llm = llm
        self.memory = memory
        self.event_bus = event_bus
        self.assigner = TaskAssigner()
        self.consensus = ConsensusEngine()

    async def analyze(self, incident: Incident) -> Decision:
        await self.memory.remember_incident(incident)
        await self._emit(incident.id, "analysis_started", "Detection triggered multi-agent workflow.")
        agent_types = self.assigner.choose_agents(incident)
        await self._emit(
            incident.id,
            "task_assignment",
            f"Assigned {len(agent_types)} specialist agents.",
            payload={"agents": [agent.role for agent in agent_types]},
        )

        agents = [agent_type(self.llm, self.memory) for agent_type in agent_types]
        findings = await asyncio.gather(*(self._run_agent(incident, agent) for agent in agents))
        consensus = self.consensus.resolve(findings)
        await self._emit(incident.id, "consensus", consensus.final_recommendation)

        decision = self._decision_from_consensus(incident, findings, consensus)
        await self._emit(
            incident.id,
            "human_approval_required",
            "Decision prepared and awaiting human-in-the-loop approval.",
        )
        return decision

    async def _run_agent(self, incident: Incident, agent) -> AgentFinding:
        await self._emit(incident.id, "agent_started", f"{agent.role} agent started.", agent.role)
        finding = await agent.analyze(incident)
        await self.memory.add_finding(incident.id, finding)
        await self._emit(
            incident.id,
            "agent_finding",
            finding.summary,
            agent.role,
            finding.model_dump(mode="json"),
        )
        return finding

    def _decision_from_consensus(self, incident, findings, consensus) -> Decision:
        risk_score = consensus.majority_risk_score
        risk_level = "critical" if risk_score >= 0.8 else "high" if risk_score >= 0.6 else "moderate"
        actions = []
        for finding in findings:
            for action in finding.recommended_actions:
                if action not in actions:
                    actions.append(action)
        return Decision(
            incident_id=incident.id,
            risk_level=risk_level,
            confidence=min(0.98, consensus.agreement_score * 0.7 + 0.25),
            impact_estimate=(
                "Potential service disruption and cascading operational impact if no action is taken."
            ),
            recommended_actions=actions[:8],
            executive_summary=(
                f"OmniSentinel analyzed '{incident.title}' through specialist agents and recommends "
                f"a {risk_level} response posture."
            ),
            explanation=(
                "The final recommendation combines anomaly detection, situational intelligence, "
                "forecasting, simulations, resource planning, and communication readiness. "
                f"Consensus outcome: {consensus.final_recommendation}"
            ),
            agent_findings=findings,
            consensus=consensus,
        )

    async def _emit(
        self,
        incident_id: str,
        event_type: str,
        message: str,
        agent: AgentRole | None = None,
        payload: dict | None = None,
    ) -> None:
        event = ReasoningEvent(
            incident_id=incident_id,
            type=event_type,
            message=message,
            agent=agent,
            payload=payload or {},
        )
        await self.memory.add_event(event)
        await self.event_bus.publish(event)

