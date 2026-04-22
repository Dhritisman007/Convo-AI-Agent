from __future__ import annotations

import re

from .state import AgentState, IntentType, LeadData

GREETING_WORDS = {
    "hi",
    "hello",
    "hey",
    "yo",
    "hola",
    "morning",
    "afternoon",
    "evening",
}

PRODUCT_KEYWORDS = {
    "autostream",
    "price",
    "pricing",
    "plan",
    "plans",
    "basic",
    "pro",
    "feature",
    "features",
    "support",
    "refund",
    "captions",
    "caption",
    "resolution",
    "video",
    "videos",
}

HIGH_INTENT_PHRASES = (
    "sign up",
    "signup",
    "get started",
    "start now",
    "start today",
    "ready to buy",
    "ready to sign up",
    "want to try",
    "want the pro plan",
    "want to subscribe",
    "i want to join",
    "i am interested",
    "i'm interested",
    "book a demo",
    "talk to sales",
    "contact sales",
    "purchase",
    "buy",
    "upgrade",
)

PLATFORM_ALIASES = {
    "youtube": "YouTube",
    "instagram": "Instagram",
    "tiktok": "TikTok",
    "linkedin": "LinkedIn",
    "facebook": "Facebook",
    "twitter": "Twitter",
    "x": "X",
    "twitch": "Twitch",
}

EMAIL_PATTERN = re.compile(r"([A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,})", re.IGNORECASE)
NAME_PATTERN = re.compile(
    r"(?:my name is|i am|i'm)\s+([a-z]+(?:\s+[a-z]+){0,2})",
    re.IGNORECASE,
)


def classify_intent(message: str, state: AgentState | None = None) -> tuple[IntentType, str]:
    lowered = message.strip().lower()
    tokens = set(re.findall(r"[a-z0-9]+", lowered))

    if state and state.get("lead_collection_active") and not state.get("tool_called"):
        return "high_intent_lead", "Continuing lead qualification from earlier turns."

    if any(phrase in lowered for phrase in HIGH_INTENT_PHRASES):
        return "high_intent_lead", "Detected a strong buying or signup signal."

    if {"try", "pro"} <= tokens or {"want", "pro"} <= tokens:
        return "high_intent_lead", "User wants to try a concrete plan."

    if _looks_like_greeting_only(tokens):
        return "greeting", "Message is a short greeting without a product request."

    if "?" in message or tokens & PRODUCT_KEYWORDS:
        return "product_or_pricing_inquiry", "Message asks about product details or pricing."

    return "product_or_pricing_inquiry", "Defaulting to a product inquiry to stay helpful."


def merge_lead_data(message: str, existing: LeadData | None = None) -> LeadData:
    lead: LeadData = dict(existing or {})
    lowered = message.strip().lower()

    email_match = EMAIL_PATTERN.search(message)
    if email_match:
        lead["email"] = email_match.group(1)

    for token, label in PLATFORM_ALIASES.items():
        if re.search(rf"\b{re.escape(token)}\b", lowered):
            lead["platform"] = label
            break

    name_match = NAME_PATTERN.search(message)
    if name_match:
        lead["name"] = _title_case(name_match.group(1))
    elif "name" not in lead and _looks_like_name_reply(message):
        lead["name"] = _title_case(message.strip())

    return lead


def missing_lead_fields(lead: LeadData | None) -> list[str]:
    current = lead or {}
    required = ("name", "email", "platform")
    return [field for field in required if not current.get(field)]


def _looks_like_greeting_only(tokens: set[str]) -> bool:
    if not tokens:
        return False
    return tokens <= GREETING_WORDS


def _looks_like_name_reply(message: str) -> bool:
    cleaned = message.strip()
    if not cleaned or EMAIL_PATTERN.search(cleaned):
        return False
    if any(symbol in cleaned for symbol in "@,.!?/"):
        return False
    words = cleaned.split()
    if len(words) > 3:
        return False
    return all(word.isalpha() for word in words)


def _title_case(value: str) -> str:
    return " ".join(part.capitalize() for part in value.split())
