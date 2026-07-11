"""
File: app/agents/threat_intel_agent.py
Purpose: Threat Intelligence Agent - grounds the investigation in retrieved
knowledge (RAG over MITRE ATT&CK + internal threat intel notes) rather than
letting the LLM guess, then maps the alert to MITRE ATT&CK techniques.

Responsibilities: RAG retrieval, MITRE mapping, IOC/attribution synthesis.
Inputs: state["alert"], state["triage"], state["investigation"].
Outputs: state["threat_intel"] = {retrieved_context, mitre_techniques, ...}.
Tools: rag.vectorstore (semantic search), tools.mitre_tool (keyword mapping).
Prompt strategy: retrieved chunks + alert context, both wrapped as untrusted
data, synthesized into a grounded structured answer (RAG reduces
hallucination risk vs. asking the LLM to invent MITRE technique IDs).
"""
from app.agents.base import append_trace, build_alert_context, step_timer, system_prompt_with_defense
from app.agents.state import SOCState
from app.llm.factory import get_llm_client
from app.rag.vectorstore import get_vectorstore
from app.security.output_validation import clamp_confidence
from app.tools import mitre_tool

AGENT_NAME = "threat_intel_agent"

_SYSTEM_PROMPT = system_prompt_with_defense(
    "You are the Threat Intelligence Agent for a SOC. Using the retrieved knowledge base "
    "context provided, synthesize IOCs, likely threat actor context, and any related CVEs "
    "for this alert. Ground every claim in the retrieved context where possible."
)


def run(state: SOCState) -> SOCState:
    alert = state["alert"]
    triage = state.get("triage", {})
    context, _ = build_alert_context(alert)
    llm = get_llm_client()
    store = get_vectorstore()

    with step_timer() as timing:
        query = f"{alert.get('title', '')} {triage.get('threat_category', '')}"
        retrieved_chunks = store.query(query, top_k=3)
        retrieved_context = "\n---\n".join(chunk["text"] for chunk in retrieved_chunks)

        keywords = [alert.get("title", ""), triage.get("threat_category", "")]
        mitre_result = mitre_tool.map_keywords_to_mitre(keywords)
        matched_techniques = mitre_result.data.get("matched_techniques", []) if mitre_result.success else []

        full_prompt = f"{context}\n\nRETRIEVED KNOWLEDGE BASE CONTEXT:\n{retrieved_context}"
        synthesis = llm.generate_structured(_SYSTEM_PROMPT, full_prompt, task="threat_intel")

    synthesis["confidence"] = clamp_confidence(synthesis.get("confidence", 0.5))
    result = {
        **synthesis,
        "mitre_techniques": [{"id": t["id"], "name": t["name"]} for t in matched_techniques],
        "retrieved_sources": [chunk["source"] for chunk in retrieved_chunks],
    }
    state["threat_intel"] = result

    append_trace(
        state,
        agent_name=AGENT_NAME,
        step="threat_intelligence",
        reasoning=synthesis.get("reasoning", "Synthesized threat intel from RAG-retrieved context."),
        input_summary=query,
        output_summary=str(result)[:800],
        tool_calls=[{"tool": "rag_vectorstore", "success": True, "chunks_returned": len(retrieved_chunks)},
                    {"tool": "mitre_attack", "success": mitre_result.success}],
        confidence=result["confidence"],
        duration_ms=timing["ms"],
    )
    return state
