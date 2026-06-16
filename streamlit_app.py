import os
from typing import Any

import requests
import streamlit as st


API_BASE_URL = os.getenv("OMNISENTINEL_API_BASE_URL", "http://localhost:8000")


st.set_page_config(
    page_title="OmniSentinel",
    page_icon="OS",
    layout="wide",
    initial_sidebar_state="expanded",
)


def api_post(path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    response = requests.post(f"{API_BASE_URL}{path}", json=payload, timeout=120)
    response.raise_for_status()
    return response.json()


def risk_badge(risk_level: str) -> None:
    colors = {
        "critical": ("#fee2e2", "#991b1b"),
        "high": ("#fef3c7", "#92400e"),
        "moderate": ("#ccfbf1", "#115e59"),
    }
    background, text = colors.get(risk_level, ("#e5e7eb", "#374151"))
    st.markdown(
        f"""
        <div style="
            display:inline-block;
            padding:6px 10px;
            border-radius:6px;
            background:{background};
            color:{text};
            font-weight:700;
            font-size:13px;
            text-transform:uppercase;">
            {risk_level} risk
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_agent_finding(finding: dict[str, Any]) -> None:
    with st.container(border=True):
        top = st.columns([2, 1, 1])
        top[0].subheader(finding["agent"].title())
        top[1].metric("Risk", f"{finding['risk_score'] * 100:.0f}%")
        top[2].metric("Confidence", f"{finding['confidence'] * 100:.0f}%")
        st.write(finding["summary"])
        st.caption(finding["rationale"])
        if finding.get("recommended_actions"):
            st.write("Recommended actions")
            for action in finding["recommended_actions"]:
                st.markdown(f"- {action}")


def render_decision(decision: dict[str, Any]) -> None:
    header = st.columns([3, 1])
    with header[0]:
        risk_badge(decision["risk_level"])
        st.title("Decision Recommendation")
        st.write(decision["executive_summary"])
    header[1].metric("Confidence", f"{decision['confidence'] * 100:.0f}%")

    st.info(decision["impact_estimate"])
    st.write(decision["explanation"])

    st.subheader("Recommended Actions")
    action_columns = st.columns(2)
    for index, action in enumerate(decision["recommended_actions"]):
        with action_columns[index % 2]:
            st.checkbox(action, value=False, key=f"action-{index}")

    st.subheader("Agent Consensus")
    consensus = decision["consensus"]
    c1, c2 = st.columns([1, 3])
    c1.metric("Agreement", f"{consensus['agreement_score'] * 100:.0f}%")
    c2.write(consensus["final_recommendation"])

    with st.expander("Conflicts and Resolution", expanded=True):
        st.write("Conflicts")
        for conflict in consensus["conflicts"]:
            st.markdown(f"- {conflict}")
        st.write("Resolved conflicts")
        for item in consensus["resolved_conflicts"]:
            st.markdown(f"- {item}")

    st.subheader("Specialist Agent Findings")
    for finding in decision["agent_findings"]:
        render_agent_finding(finding)


def submit_approval(incident_id: str, status: str, notes: str) -> None:
    api_post(
        f"/api/incidents/{incident_id}/approval",
        {
            "status": status,
            "reviewer": "Incident Commander",
            "notes": notes,
        },
    )
    st.success(f"Approval status recorded: {status}")


if "incident" not in st.session_state:
    st.session_state.incident = None
if "decision" not in st.session_state:
    st.session_state.decision = None


with st.sidebar:
    st.title("OmniSentinel")
    st.caption("Watching Everything, Missing Nothing")
    st.divider()
    st.write("FastAPI Backend")
    st.code(API_BASE_URL)
    st.divider()
    st.write("Core Agents")
    st.markdown(
        """
        - Detection
        - Intelligence
        - Forecast
        - Simulation
        - Resource
        - Communication
        - Decision
        """
    )


st.title("AI Command Center")
st.write(
    "Multi-agent crisis intelligence dashboard for detecting, analyzing, predicting, "
    "and responding to high-risk incidents."
)

left, right = st.columns([0.9, 1.1], gap="large")

with left:
    st.subheader("Incident Intake")
    title = st.text_input("Incident title", "Hospital ransomware attack")
    crisis_type = st.selectbox(
        "Crisis type",
        [
            "cyberattack",
            "infrastructure_failure",
            "natural_disaster",
            "supply_chain_disruption",
            "public_health_crisis",
            "public_security_threat",
            "unknown",
        ],
    )
    description = st.text_area(
        "Situation description",
        (
            "Abnormal outbound traffic from radiology servers, failed EHR logins, "
            "backup service disabled, patient intake delays, and suspected lateral movement."
        ),
        height=150,
    )

    st.subheader("Multimodal Evidence")
    log_content = st.text_area(
        "Log evidence",
        "03:14 suspicious SMB traffic, repeated login failures, backup agent stopped",
        height=90,
    )
    document_content = st.text_area(
        "Document evidence",
        "SOC analyst reports suspected ransomware behavior across clinical systems",
        height=90,
    )
    image_content = st.text_area(
        "Image observation",
        "Emergency department queue length is increasing while check-in terminals fail",
        height=90,
    )

    run = st.button("Run Multi-Agent Analysis", type="primary", use_container_width=True)

    if run:
        evidence = [
            {
                "source": "server.log",
                "modality": "log",
                "content": log_content,
                "metadata": {"demo": True},
            },
            {
                "source": "security-brief.pdf",
                "modality": "document",
                "content": document_content,
                "metadata": {"demo": True},
            },
            {
                "source": "camera-frame.jpg",
                "modality": "image",
                "content": image_content,
                "metadata": {"demo": True},
            },
        ]

        with st.status("Running OmniSentinel agent workflow...", expanded=True) as status:
            st.write("Creating incident record")
            incident = api_post(
                "/api/incidents",
                {
                    "title": title,
                    "description": description,
                    "crisis_type": crisis_type,
                    "evidence": evidence,
                },
            )
            st.session_state.incident = incident

            st.write("Assigning specialist agents")
            st.write("Building shared memory and vector context")
            st.write("Running detection, intelligence, forecast, simulation, resource, and communication agents")
            decision = api_post(f"/api/incidents/{incident['id']}/analyze")
            st.session_state.decision = decision
            status.update(label="Analysis complete", state="complete")

with right:
    if st.session_state.decision is None:
        st.subheader("Decision Output")
        st.info("Run the multi-agent analysis to generate a decision recommendation.")
    else:
        render_decision(st.session_state.decision)

        st.subheader("Human-in-the-loop Approval")
        approval_notes = st.text_area("Reviewer notes", "Reviewed by incident commander.")
        approval_columns = st.columns(3)
        incident_id = st.session_state.incident["id"]

        if approval_columns[0].button("Approve", use_container_width=True):
            submit_approval(incident_id, "approved", approval_notes)
        if approval_columns[1].button("Request Changes", use_container_width=True):
            submit_approval(incident_id, "changes_requested", approval_notes)
        if approval_columns[2].button("Reject", use_container_width=True):
            submit_approval(incident_id, "rejected", approval_notes)

