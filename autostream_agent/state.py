from __future__ import annotations

from typing import Literal, TypedDict

IntentType = Literal[
    "greeting",
    "product_or_pricing_inquiry",
    "high_intent_lead",
]


class LeadData(TypedDict, total=False):
    name: str
    email: str
    platform: str


class AgentState(TypedDict, total=False):
    messages: list[dict[str, str]]
    user_message: str
    current_intent: IntentType
    intent_reason: str
    retrieved_context: list[str]
    lead: LeadData
    missing_lead_fields: list[str]
    lead_collection_active: bool
    tool_called: bool
    tool_result: str | None
    assistant_response: str
