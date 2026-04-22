from __future__ import annotations

from pathlib import Path

from .intents import PRODUCT_KEYWORDS, classify_intent, merge_lead_data, missing_lead_fields
from .kb import KnowledgeBase
from .llm import build_optional_llm, maybe_rewrite_answer
from .state import AgentState, LeadData
from .tools import mock_lead_capture

try:
    from langgraph.graph import END, StateGraph
except ImportError:
    END = "__end__"
    StateGraph = None


DEFAULT_KB_PATH = Path(__file__).resolve().parent.parent / "data" / "autostream_knowledge_base.json"


class AutoStreamAgent:
    def __init__(self, kb_path: str | Path = DEFAULT_KB_PATH) -> None:
        self.kb = KnowledgeBase(kb_path)
        self.llm = build_optional_llm()
        self.graph = build_graph(self.kb, self.llm)
        self.state: AgentState = {
            "messages": [],
            "lead": {},
            "missing_lead_fields": [],
            "lead_collection_active": False,
            "tool_called": False,
        }

    def reply(self, user_message: str) -> str:
        result = self.graph.invoke({**self.state, "user_message": user_message})
        self.state = {
            "messages": result.get("messages", []),
            "lead": result.get("lead", {}),
            "missing_lead_fields": result.get("missing_lead_fields", []),
            "lead_collection_active": result.get("lead_collection_active", False),
            "tool_called": result.get("tool_called", False),
            "current_intent": result.get("current_intent", "product_or_pricing_inquiry"),
            "intent_reason": result.get("intent_reason", ""),
        }
        return result["assistant_response"]

    def reset(self) -> None:
        self.state = {
            "messages": [],
            "lead": {},
            "missing_lead_fields": [],
            "lead_collection_active": False,
            "tool_called": False,
        }


def build_graph(kb: KnowledgeBase, llm):
    nodes = _GraphNodes(kb, llm)

    if StateGraph is None:
        return _SequentialGraph(nodes)

    graph = StateGraph(AgentState)
    graph.add_node("classify_intent", nodes.classify_intent)
    graph.add_node("retrieve_context", nodes.retrieve_context)
    graph.add_node("collect_lead_details", nodes.collect_lead_details)
    graph.add_node("capture_lead", nodes.capture_lead)
    graph.add_node("compose_response", nodes.compose_response)

    graph.set_entry_point("classify_intent")
    graph.add_conditional_edges(
        "classify_intent",
        _route_after_intent,
        {
            "retrieve_context": "retrieve_context",
            "compose_response": "compose_response",
        },
    )
    graph.add_conditional_edges(
        "retrieve_context",
        _route_after_retrieval,
        {
            "collect_lead_details": "collect_lead_details",
            "compose_response": "compose_response",
        },
    )
    graph.add_conditional_edges(
        "collect_lead_details",
        _route_after_collection,
        {
            "capture_lead": "capture_lead",
            "compose_response": "compose_response",
        },
    )
    graph.add_edge("capture_lead", "compose_response")
    graph.add_edge("compose_response", END)
    return graph.compile()


class _GraphNodes:
    def __init__(self, kb: KnowledgeBase, llm) -> None:
        self.kb = kb
        self.llm = llm

    def classify_intent(self, state: AgentState) -> AgentState:
        messages = list(state.get("messages", []))
        messages.append({"role": "user", "content": state["user_message"]})
        intent, reason = classify_intent(state["user_message"], state)
        return {
            "messages": messages,
            "current_intent": intent,
            "intent_reason": reason,
            "tool_result": None,
            "assistant_response": "",
            "retrieved_context": [],
        }

    def retrieve_context(self, state: AgentState) -> AgentState:
        return {"retrieved_context": self.kb.retrieve(state["user_message"])}

    def collect_lead_details(self, state: AgentState) -> AgentState:
        lead = merge_lead_data(state["user_message"], state.get("lead"))
        missing = missing_lead_fields(lead)
        return {
            "lead": lead,
            "missing_lead_fields": missing,
            "lead_collection_active": bool(missing) and not state.get("tool_called", False),
        }

    def capture_lead(self, state: AgentState) -> AgentState:
        lead = state["lead"]
        result = mock_lead_capture(lead["name"], lead["email"], lead["platform"])
        return {
            "tool_called": True,
            "tool_result": result,
            "lead_collection_active": False,
        }

    def compose_response(self, state: AgentState) -> AgentState:
        response = _build_response(state, self.kb, self.llm)
        messages = list(state.get("messages", []))
        messages.append({"role": "assistant", "content": response})
        return {"assistant_response": response, "messages": messages}


class _SequentialGraph:
    def __init__(self, nodes: _GraphNodes) -> None:
        self.nodes = nodes

    def invoke(self, state: AgentState) -> AgentState:
        current = dict(state)
        current.update(self.nodes.classify_intent(current))

        if current["current_intent"] != "greeting":
            current.update(self.nodes.retrieve_context(current))

            if current["current_intent"] == "high_intent_lead":
                current.update(self.nodes.collect_lead_details(current))

                if not current.get("missing_lead_fields") and not current.get("tool_called"):
                    current.update(self.nodes.capture_lead(current))

        current.update(self.nodes.compose_response(current))
        return current


def _route_after_intent(state: AgentState) -> str:
    if state["current_intent"] == "greeting":
        return "compose_response"
    return "retrieve_context"


def _route_after_retrieval(state: AgentState) -> str:
    if state["current_intent"] == "high_intent_lead":
        return "collect_lead_details"
    return "compose_response"


def _route_after_collection(state: AgentState) -> str:
    if not state.get("missing_lead_fields") and not state.get("tool_called"):
        return "capture_lead"
    return "compose_response"


def _build_response(state: AgentState, kb: KnowledgeBase, llm) -> str:
    intent = state["current_intent"]
    query = state["user_message"]
    context = state.get("retrieved_context", [])

    if state.get("tool_result"):
        lead = state.get("lead", {})
        return (
            f"Perfect, I have captured your details for the AutoStream team. "
            f"Recorded lead: {lead.get('name')}, {lead.get('email')}, {lead.get('platform')}."
        )

    if intent == "greeting":
        return (
            "Hi! I am the AutoStream assistant. I can help with pricing, plan features, "
            "refund policy, support details, or getting you started with a plan."
        )

    grounded_answer = kb.answer(query, context)
    grounded_answer = maybe_rewrite_answer(llm, query, grounded_answer, context, intent)

    if intent != "high_intent_lead":
        return grounded_answer

    lead = state.get("lead", {})
    missing = state.get("missing_lead_fields", [])
    if _is_detail_only_turn(query):
        return _lead_prompt(lead, missing)
    return f"{grounded_answer}\n\n{_lead_prompt(lead, missing)}"


def _lead_prompt(lead: LeadData, missing: list[str]) -> str:
    if not missing:
        return "Thanks, I have your name, email, and creator platform. Submitting your lead now."

    labels = {
        "name": "your name",
        "email": "your email address",
        "platform": "your creator platform",
    }
    missing_text = _format_human_list([labels[field] for field in missing])

    notes = []
    if lead.get("platform"):
        notes.append(f"I already noted your platform as {lead['platform']}.")
    if lead.get("name"):
        notes.append(f"I already have your name as {lead['name']}.")
    if lead.get("email"):
        notes.append(f"I already have your email as {lead['email']}.")

    prefix = (
        "The Pro plan is a great fit if you want unlimited videos, 4K exports, and AI captions. "
        "To continue, please share "
    )
    extra = " ".join(notes)
    return f"{prefix}{missing_text}. {extra}".strip()


def _is_detail_only_turn(query: str) -> bool:
    lowered = query.lower()
    tokens = {token for token in lowered.replace("@", " ").split() if token}
    if "@" in query:
        return True
    if "?" in query:
        return False
    return bool(tokens) and not (tokens & PRODUCT_KEYWORDS) and len(tokens) <= 6


def _format_human_list(items: list[str]) -> str:
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return ", ".join(items[:-1]) + f", and {items[-1]}"
