from omnisentinel.llm import ReasoningClient
from omnisentinel.memory import SharedAgentMemory, evidence_to_context
from omnisentinel.models import AgentFinding, AgentRole, Incident


class CrisisAgent:
    role: AgentRole
    mission: str

    def __init__(self, llm: ReasoningClient, memory: SharedAgentMemory) -> None:
        self.llm = llm
        self.memory = memory

    async def analyze(self, incident: Incident) -> AgentFinding:
        retrieval = await self.memory.retrieve(f"{incident.title} {incident.description}")
        context = "\n".join(hit.text for hit in retrieval) or "No prior memory."
        fallback = self._fallback(incident)
        payload = await self.llm.complete_json(
            system=(
                "You are an OmniSentinel specialist agent. Return compact JSON with keys "
                "summary, risk_score, confidence, recommended_actions, evidence_refs, rationale."
            ),
            prompt=(
                f"Role: {self.role}\nMission: {self.mission}\nIncident: {incident.title}\n"
                f"Description: {incident.description}\nEvidence:\n{evidence_to_context(incident.evidence)}\n"
                f"Relevant memory:\n{context}"
            ),
            fallback=fallback,
        )
        return AgentFinding(agent=self.role, **payload)

    def _fallback(self, incident: Incident) -> dict[str, object]:
        text = f"{incident.title} {incident.description}".lower()
        cyber_terms = ["ransomware", "server", "network", "backup", "login", "ehr"]
        disaster_terms = ["flood", "rain", "earthquake", "evacuation", "water"]
        risk = 0.45
        if any(term in text for term in cyber_terms):
            risk += 0.3
        if any(term in text for term in disaster_terms):
            risk += 0.25
        risk = min(risk, 0.95)
        return {
            "summary": f"{self.role.title()} agent found crisis indicators requiring coordination.",
            "risk_score": risk,
            "confidence": 0.78,
            "recommended_actions": self.default_actions(),
            "evidence_refs": [item.source for item in incident.evidence[:3]],
            "rationale": f"{self.mission} Evidence and incident language indicate elevated operational risk.",
        }

    def default_actions(self) -> list[str]:
        return ["Continue monitoring and share findings with the decision agent."]


class DetectionAgent(CrisisAgent):
    role = AgentRole.DETECTION
    mission = "Detect anomalies and early crisis signals across live sources."

    def default_actions(self) -> list[str]:
        return ["Escalate anomaly", "Increase telemetry sampling", "Preserve raw logs"]


class IntelligenceAgent(CrisisAgent):
    role = AgentRole.INTELLIGENCE
    mission = "Connect documents, images, logs, and reports into one situational picture."

    def default_actions(self) -> list[str]:
        return ["Correlate affected assets", "Validate source reliability", "Create situation map"]


class ForecastAgent(CrisisAgent):
    role = AgentRole.FORECAST
    mission = "Predict likely next developments and their timing."

    def default_actions(self) -> list[str]:
        return ["Estimate spread window", "Identify high-risk dependencies", "Update forecast hourly"]


class SimulationAgent(CrisisAgent):
    role = AgentRole.SIMULATION
    mission = "Compare alternative response strategies and consequences."

    def default_actions(self) -> list[str]:
        return ["Simulate isolation", "Simulate backup restore", "Compare hybrid response"]


class ResourceAgent(CrisisAgent):
    role = AgentRole.RESOURCE
    mission = "Determine people, infrastructure, logistics, and backup resource needs."

    def default_actions(self) -> list[str]:
        return ["Assign response team", "Reserve backup infrastructure", "Prepare surge capacity"]


class CommunicationAgent(CrisisAgent):
    role = AgentRole.COMMUNICATION
    mission = "Translate analysis into executive summaries, briefings, and notifications."

    def default_actions(self) -> list[str]:
        return ["Draft executive briefing", "Prepare stakeholder notice", "Maintain decision log"]

