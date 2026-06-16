"use client";

import { Activity, CheckCircle2, FileText, Radio, ShieldAlert, Users } from "lucide-react";
import type { ReactNode } from "react";
import { useMemo, useState } from "react";

type Evidence = {
  source: string;
  modality: "document" | "image" | "log" | "text";
  content: string;
};

type Incident = {
  id: string;
  title: string;
  description: string;
  approval_status: string;
};

type Decision = {
  risk_level: string;
  confidence: number;
  impact_estimate: string;
  recommended_actions: string[];
  executive_summary: string;
  explanation: string;
  consensus: {
    agreement_score: number;
    conflicts: string[];
    resolved_conflicts: string[];
    final_recommendation: string;
  };
  agent_findings: Array<{
    agent: string;
    summary: string;
    risk_score: number;
    confidence: number;
    rationale: string;
    recommended_actions: string[];
  }>;
};

type ReasoningEvent = {
  type: string;
  message: string;
  agent?: string;
};

const API = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export default function Home() {
  const [title, setTitle] = useState("Hospital ransomware attack");
  const [description, setDescription] = useState(
    "Abnormal outbound traffic from radiology servers, failed EHR logins, backup service disabled, patient intake delays, and suspected lateral movement."
  );
  const [evidence, setEvidence] = useState<Evidence[]>([
    {
      source: "server.log",
      modality: "log",
      content: "03:14 suspicious SMB traffic, repeated login failures, backup agent stopped"
    },
    {
      source: "security-brief.pdf",
      modality: "document",
      content: "SOC analyst reports suspected ransomware behavior across clinical systems"
    },
    {
      source: "camera-frame.jpg",
      modality: "image",
      content: "Emergency department queue length is increasing while check-in terminals fail"
    }
  ]);
  const [incident, setIncident] = useState<Incident | null>(null);
  const [decision, setDecision] = useState<Decision | null>(null);
  const [events, setEvents] = useState<ReasoningEvent[]>([]);
  const [busy, setBusy] = useState(false);

  const riskTone = useMemo(() => {
    if (!decision) return "bg-slate-200 text-slate-700";
    if (decision.risk_level === "critical") return "bg-red-100 text-red-800";
    if (decision.risk_level === "high") return "bg-amber-100 text-amber-800";
    return "bg-teal-100 text-teal-800";
  }, [decision]);

  async function runAnalysis() {
    setBusy(true);
    setDecision(null);
    setEvents([]);
    const created = await fetch(`${API}/api/incidents`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title,
        description,
        crisis_type: "cyberattack",
        evidence
      })
    }).then((response) => response.json());
    setIncident(created);

    const source = new EventSource(`${API}/api/incidents/${created.id}/stream`);
    source.onmessage = (message) => {
      setEvents((current) => [...current, JSON.parse(message.data)]);
    };

    const analyzed = await fetch(`${API}/api/incidents/${created.id}/analyze`, {
      method: "POST"
    }).then((response) => response.json());
    setDecision(analyzed);
    source.close();
    setBusy(false);
  }

  async function approve(status: "approved" | "rejected" | "changes_requested") {
    if (!incident) return;
    await fetch(`${API}/api/incidents/${incident.id}/approval`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status, reviewer: "Incident Commander", notes: "Reviewed in demo UI" })
    });
    setIncident({ ...incident, approval_status: status });
  }

  function updateEvidence(index: number, content: string) {
    setEvidence((current) =>
      current.map((item, itemIndex) => (itemIndex === index ? { ...item, content } : item))
    );
  }

  return (
    <main className="min-h-screen">
      <section className="border-b border-slate-300 bg-white">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 px-5 py-6 md:flex-row md:items-end md:justify-between">
          <div>
            <div className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wide text-signal">
              <ShieldAlert size={18} />
              AI Command Center
            </div>
            <h1 className="mt-2 text-3xl font-bold text-ink">OmniSentinel</h1>
            <p className="mt-1 max-w-3xl text-sm text-slate-600">
              Watching everything, missing nothing. Seven specialist agents transform crisis
              signals into explainable, approved decisions.
            </p>
          </div>
          <button
            onClick={runAnalysis}
            disabled={busy}
            className="inline-flex h-11 items-center justify-center gap-2 rounded-md bg-ink px-4 text-sm font-semibold text-white"
          >
            <Activity size={18} />
            {busy ? "Analyzing" : "Run Analysis"}
          </button>
        </div>
      </section>

      <section className="mx-auto grid max-w-7xl gap-4 px-5 py-5 lg:grid-cols-[360px_1fr]">
        <aside className="space-y-4">
          <div className="rounded-lg border border-slate-300 bg-white p-4">
            <label className="text-xs font-semibold uppercase text-slate-500">Incident</label>
            <input
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              className="mt-2 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
            <textarea
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              rows={5}
              className="mt-3 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div className="rounded-lg border border-slate-300 bg-white p-4">
            <div className="mb-3 flex items-center gap-2 text-sm font-semibold">
              <FileText size={17} />
              Multimodal Evidence
            </div>
            <div className="space-y-3">
              {evidence.map((item, index) => (
                <div key={item.source}>
                  <div className="mb-1 text-xs font-medium uppercase text-slate-500">
                    {item.modality} - {item.source}
                  </div>
                  <textarea
                    value={item.content}
                    onChange={(event) => updateEvidence(index, event.target.value)}
                    rows={3}
                    className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
              ))}
            </div>
          </div>
        </aside>

        <div className="space-y-4">
          <div className="grid gap-4 md:grid-cols-3">
            <Metric icon={<Radio size={18} />} label="Live Events" value={events.length.toString()} />
            <Metric
              icon={<Users size={18} />}
              label="Agent Findings"
              value={(decision?.agent_findings.length ?? 0).toString()}
            />
            <Metric
              icon={<CheckCircle2 size={18} />}
              label="Approval"
              value={incident?.approval_status ?? "pending"}
            />
          </div>

          {decision && (
            <section className="rounded-lg border border-slate-300 bg-white p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className={`inline-flex rounded px-2 py-1 text-xs font-bold ${riskTone}`}>
                    {decision.risk_level.toUpperCase()} RISK
                  </div>
                  <h2 className="mt-3 text-xl font-bold">{decision.executive_summary}</h2>
                </div>
                <div className="text-right text-sm text-slate-600">
                  Confidence
                  <div className="text-2xl font-bold text-ink">
                    {Math.round(decision.confidence * 100)}%
                  </div>
                </div>
              </div>
              <p className="mt-3 text-sm leading-6 text-slate-700">{decision.explanation}</p>
              <p className="mt-2 text-sm font-medium text-slate-800">{decision.impact_estimate}</p>
              <div className="mt-4 flex flex-wrap gap-2">
                {decision.recommended_actions.map((action) => (
                  <span key={action} className="rounded bg-slate-100 px-2 py-1 text-xs text-slate-700">
                    {action}
                  </span>
                ))}
              </div>
              <div className="mt-5 flex flex-wrap gap-2">
                <button onClick={() => approve("approved")} className="rounded-md bg-signal px-3 py-2 text-sm font-semibold text-white">
                  Approve
                </button>
                <button onClick={() => approve("changes_requested")} className="rounded-md bg-amber-600 px-3 py-2 text-sm font-semibold text-white">
                  Request Changes
                </button>
                <button onClick={() => approve("rejected")} className="rounded-md bg-alert px-3 py-2 text-sm font-semibold text-white">
                  Reject
                </button>
              </div>
            </section>
          )}

          <section className="grid gap-4 xl:grid-cols-2">
            <div className="rounded-lg border border-slate-300 bg-white p-4">
              <h2 className="text-sm font-bold uppercase text-slate-600">Live Reasoning</h2>
              <div className="mt-3 max-h-80 space-y-2 overflow-auto">
                {events.length === 0 && <p className="text-sm text-slate-500">No events yet.</p>}
                {events.map((event, index) => (
                  <div key={`${event.type}-${index}`} className="border-l-2 border-signal bg-panel px-3 py-2">
                    <div className="text-xs font-semibold uppercase text-slate-500">
                      {event.agent ?? event.type}
                    </div>
                    <p className="text-sm text-slate-800">{event.message}</p>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-lg border border-slate-300 bg-white p-4">
              <h2 className="text-sm font-bold uppercase text-slate-600">Agent Consensus</h2>
              {decision ? (
                <div className="mt-3 space-y-3">
                  <p className="text-sm text-slate-800">{decision.consensus.final_recommendation}</p>
                  <div className="text-sm">
                    Agreement: {Math.round(decision.consensus.agreement_score * 100)}%
                  </div>
                  {decision.agent_findings.map((finding) => (
                    <div key={finding.agent} className="rounded-md border border-slate-200 p-3">
                      <div className="text-sm font-semibold capitalize">{finding.agent}</div>
                      <p className="mt-1 text-sm text-slate-700">{finding.summary}</p>
                      <p className="mt-1 text-xs text-slate-500">{finding.rationale}</p>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="mt-3 text-sm text-slate-500">Run an analysis to see consensus.</p>
              )}
            </div>
          </section>
        </div>
      </section>
    </main>
  );
}

function Metric({ icon, label, value }: { icon: ReactNode; label: string; value: string }) {
  return (
    <div className="rounded-lg border border-slate-300 bg-white p-4">
      <div className="flex items-center gap-2 text-xs font-bold uppercase text-slate-500">
        {icon}
        {label}
      </div>
      <div className="mt-2 text-2xl font-bold text-ink">{value}</div>
    </div>
  );
}
