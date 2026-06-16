import json
from collections.abc import AsyncIterator

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from omnisentinel.config import Settings, get_settings
from omnisentinel.event_bus import event_bus
from omnisentinel.llm import ReasoningClient
from omnisentinel.memory import SharedAgentMemory
from omnisentinel.models import ApprovalRequest, Decision, Incident, IncidentCreate
from omnisentinel.orchestrator import OmniSentinelOrchestrator

app = FastAPI(title="OmniSentinel API", version="0.1.0")
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def get_db() -> AsyncIOMotorDatabase:
    client: AsyncIOMotorClient = app.state.mongo_client
    return client[settings.mongo_db]


async def get_memory(db: AsyncIOMotorDatabase = Depends(get_db)) -> SharedAgentMemory:
    return SharedAgentMemory(db)


@app.on_event("startup")
async def startup() -> None:
    app.state.mongo_client = AsyncIOMotorClient(settings.mongo_uri)


@app.on_event("shutdown")
async def shutdown() -> None:
    app.state.mongo_client.close()


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/incidents", response_model=Incident)
async def create_incident(
    payload: IncidentCreate, db: AsyncIOMotorDatabase = Depends(get_db)
) -> Incident:
    incident = Incident(**payload.model_dump())
    await db.incidents.insert_one(incident.model_dump(mode="json"))
    return incident


@app.get("/api/incidents", response_model=list[Incident])
async def list_incidents(db: AsyncIOMotorDatabase = Depends(get_db)) -> list[Incident]:
    records = await db.incidents.find().sort("created_at", -1).to_list(length=50)
    return [Incident(**record) for record in records]


@app.post("/api/incidents/{incident_id}/analyze", response_model=Decision)
async def analyze_incident(
    incident_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    memory: SharedAgentMemory = Depends(get_memory),
    current_settings: Settings = Depends(get_settings),
) -> Decision:
    record = await db.incidents.find_one({"id": incident_id})
    if record is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    incident = Incident(**record)
    orchestrator = OmniSentinelOrchestrator(
        ReasoningClient(current_settings), memory=memory, event_bus=event_bus
    )
    decision = await orchestrator.analyze(incident)
    await db.decisions.update_one(
        {"incident_id": incident_id}, {"$set": decision.model_dump(mode="json")}, upsert=True
    )
    return decision


@app.get("/api/incidents/{incident_id}/decision", response_model=Decision)
async def get_decision(incident_id: str, db: AsyncIOMotorDatabase = Depends(get_db)) -> Decision:
    record = await db.decisions.find_one({"incident_id": incident_id})
    if record is None:
        raise HTTPException(status_code=404, detail="Decision not found")
    return Decision(**record)


@app.post("/api/incidents/{incident_id}/approval")
async def approve_decision(
    incident_id: str,
    approval: ApprovalRequest,
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> dict[str, str]:
    await db.approvals.insert_one({"incident_id": incident_id, **approval.model_dump(mode="json")})
    await db.incidents.update_one(
        {"id": incident_id}, {"$set": {"approval_status": approval.status.value}}
    )
    return {"status": "recorded"}


@app.get("/api/incidents/{incident_id}/stream")
async def stream_reasoning(incident_id: str) -> StreamingResponse:
    async def events() -> AsyncIterator[str]:
        async for event in event_bus.subscribe(incident_id):
            yield f"data: {json.dumps(event.model_dump(mode='json'))}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")

