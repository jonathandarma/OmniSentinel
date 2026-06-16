import pytest

from omnisentinel.config import Settings
from omnisentinel.event_bus import EventBus
from omnisentinel.llm import ReasoningClient
from omnisentinel.memory import SharedAgentMemory
from omnisentinel.models import CrisisType, Evidence, Incident, Modality
from omnisentinel.orchestrator import OmniSentinelOrchestrator


@pytest.mark.asyncio
async def test_orchestrator_handles_hospital_ransomware() -> None:
    incident = Incident(
        title="Ransomware attack on hospital",
        description="Abnormal network traffic, disabled backup service, and EHR login failures.",
        crisis_type=CrisisType.CYBERATTACK,
        evidence=[
            Evidence(
                source="server.log",
                modality=Modality.LOG,
                content="Radiology server beaconing and lateral movement suspected.",
            )
        ],
    )
    memory = SharedAgentMemory()
    orchestrator = OmniSentinelOrchestrator(
        ReasoningClient(Settings(openai_api_key=None)), memory, EventBus()
    )

    decision = await orchestrator.analyze(incident)

    assert decision.risk_level in {"high", "critical"}
    assert decision.requires_human_approval is True
    assert len(decision.agent_findings) >= 5

