import hashlib
import math
from collections import Counter
from dataclasses import dataclass

from motor.motor_asyncio import AsyncIOMotorDatabase

from omnisentinel.models import AgentFinding, Evidence, Incident, ReasoningEvent


def _tokenize(text: str) -> list[str]:
    return [token.lower() for token in text.replace("/", " ").replace("-", " ").split() if token]


def _embed(text: str, dimensions: int = 64) -> list[float]:
    vector = [0.0] * dimensions
    for token, count in Counter(_tokenize(text)).items():
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        vector[int.from_bytes(digest[:2], "big") % dimensions] += float(count)
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def _cosine(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right, strict=False))


@dataclass
class MemoryHit:
    text: str
    score: float
    source: str


class SharedAgentMemory:
    def __init__(self, db: AsyncIOMotorDatabase | None = None) -> None:
        self.db = db
        self._events: list[ReasoningEvent] = []
        self._findings: list[AgentFinding] = []
        self._vectors: list[dict[str, object]] = []

    async def remember_incident(self, incident: Incident) -> None:
        texts = [incident.description, *(item.content for item in incident.evidence)]
        for index, text in enumerate(texts):
            await self.add_vector(text=text, source=f"{incident.id}:{index}")
        if self.db is not None:
            await self.db.incidents.update_one(
                {"id": incident.id}, {"$set": incident.model_dump(mode="json")}, upsert=True
            )

    async def add_event(self, event: ReasoningEvent) -> None:
        self._events.append(event)
        if self.db is not None:
            await self.db.events.insert_one(event.model_dump(mode="json"))

    async def add_finding(self, incident_id: str, finding: AgentFinding) -> None:
        self._findings.append(finding)
        if self.db is not None:
            await self.db.findings.insert_one(
                {"incident_id": incident_id, **finding.model_dump(mode="json")}
            )

    async def add_vector(self, text: str, source: str) -> None:
        record = {"text": text, "source": source, "embedding": _embed(text)}
        self._vectors.append(record)
        if self.db is not None:
            await self.db.vector_memory.insert_one(record)

    async def retrieve(self, query: str, limit: int = 4) -> list[MemoryHit]:
        query_embedding = _embed(query)
        records = list(self._vectors)
        if self.db is not None:
            records.extend(await self.db.vector_memory.find().to_list(length=250))
        ranked = sorted(
            (
                MemoryHit(
                    text=str(record["text"]),
                    source=str(record["source"]),
                    score=_cosine(query_embedding, list(record["embedding"])),
                )
                for record in records
            ),
            key=lambda hit: hit.score,
            reverse=True,
        )
        return ranked[:limit]


def evidence_to_context(evidence: list[Evidence]) -> str:
    if not evidence:
        return "No external evidence supplied."
    return "\n".join(f"[{item.modality}] {item.source}: {item.content}" for item in evidence)

