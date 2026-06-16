# OmniSentinel

Autonomous Multi-Agent Crisis Intelligence Platform.

OmniSentinel turns scattered crisis data into coordinated intelligence through seven specialist agents:
Detection, Intelligence, Forecast, Simulation, Resource, Communication, and Decision.

## Stack

- Python 3.12, FastAPI, Pydantic v2, AsyncIO
- OpenAI Responses API with deterministic local fallback
- MongoDB with shared agent memory and human approval records
- In-process async event bus
- Vector memory for RAG-style retrieval
- Agent consensus, conflict resolution, dynamic task assignment
- Server-sent events for live reasoning streams
- React, Next.js, TailwindCSS, TypeScript
- Docker, GitHub Actions, pytest, Ruff, Black

## Quick Start

```bash
cp backend/.env.example backend/.env
docker compose up --build
```

Then open:

- API: http://localhost:8000/docs
- Dashboard: http://localhost:3000

The app works without an OpenAI key by using deterministic demo reasoning. Add `OPENAI_API_KEY` to `backend/.env` to use the Responses API.

## Demo Scenario

Use this sample incident in the dashboard:

```text
Hospital ransomware indicators: abnormal outbound traffic from radiology servers,
failed logins across EHR systems, backup service disabled, patient intake delays,
and security team reporting suspected lateral movement.
```

## API Highlights

- `POST /api/incidents` creates a multimodal incident.
- `POST /api/incidents/{id}/analyze` runs async multi-agent analysis.
- `GET /api/incidents/{id}/stream` streams live reasoning events.
- `GET /api/incidents/{id}/decision` returns the explainable final decision.
- `POST /api/incidents/{id}/approval` records human approval, rejection, or requested changes.

## Development

Backend:

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
uvicorn omnisentinel.main:app --reload
pytest
ruff check .
black --check .
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

