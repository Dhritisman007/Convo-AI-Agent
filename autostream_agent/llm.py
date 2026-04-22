from __future__ import annotations

import os


def build_optional_llm():
    if not os.getenv("OPENAI_API_KEY"):
        return None

    try:
        from langchain_openai import ChatOpenAI
    except ImportError:
        return None

    return ChatOpenAI(
        model=os.getenv("AUTOSTREAM_MODEL", "gpt-4o-mini"),
        temperature=0,
    )


def maybe_rewrite_answer(
    llm,
    user_message: str,
    grounded_answer: str,
    retrieved_context: list[str],
    intent: str,
) -> str:
    if llm is None:
        return grounded_answer

    try:
        from langchain_core.messages import HumanMessage, SystemMessage
    except ImportError:
        return grounded_answer

    prompt = (
        "You are an AutoStream sales assistant. Keep the answer concise, factual, and grounded "
        "only in the supplied context. Do not invent pricing, policies, or features.\n\n"
        f"Intent: {intent}\n"
        f"Grounded answer draft:\n{grounded_answer}\n\n"
        f"Retrieved context:\n- " + "\n- ".join(retrieved_context or ["No extra context"]) + "\n\n"
        f"User message: {user_message}"
    )

    try:
        response = llm.invoke(
            [
                SystemMessage(content="Rewrite the draft answer without changing its facts."),
                HumanMessage(content=prompt),
            ]
        )
        content = getattr(response, "content", "") or ""
        return content.strip() or grounded_answer
    except Exception:
        return grounded_answer
