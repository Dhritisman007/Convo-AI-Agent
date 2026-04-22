from __future__ import annotations

import json
import re
from pathlib import Path


class KnowledgeBase:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.data = json.loads(self.path.read_text(encoding="utf-8"))
        self.snippets = self._build_snippets()

    def _build_snippets(self) -> list[dict[str, object]]:
        snippets: list[dict[str, object]] = [
            {
                "text": self.data["product_summary"],
                "tokens": self._tokenize(self.data["product_summary"]),
            }
        ]

        for plan in self.data["plans"]:
            details = [plan["video_limit"], plan["resolution"]]
            if plan["features"]:
                details.append(", ".join(plan["features"]))
            text = f"{plan['name']} plan costs {plan['price']}, includes " + ", ".join(details) + "."
            snippets.append({"text": text, "tokens": self._tokenize(text)})

        for policy in self.data["policies"]:
            snippets.append({"text": policy, "tokens": self._tokenize(policy)})

        return snippets

    @staticmethod
    def _tokenize(text: str) -> set[str]:
        return set(re.findall(r"[a-z0-9]+", text.lower()))

    def retrieve(self, query: str, limit: int = 4) -> list[str]:
        query_tokens = self._tokenize(query)
        scored: list[tuple[int, str]] = []

        for snippet in self.snippets:
            overlap = len(query_tokens & snippet["tokens"])
            if overlap:
                scored.append((overlap, str(snippet["text"])))

        if not scored:
            return [str(snippet["text"]) for snippet in self.snippets[:limit]]

        scored.sort(key=lambda item: item[0], reverse=True)
        return [text for _, text in scored[:limit]]

    def answer(self, query: str, context: list[str]) -> str:
        lowered = query.lower()

        if any(keyword in lowered for keyword in {"price", "pricing", "plan", "plans", "cost"}):
            return self._pricing_answer()

        if "refund" in lowered:
            return "AutoStream has a no-refund policy after the first 7 days."

        if "support" in lowered:
            return "24/7 support is available only on the Pro plan."

        if any(keyword in lowered for keyword in {"feature", "features", "caption", "resolution", "videos"}):
            return self._features_answer()

        summary = self.data["product_summary"]
        if context:
            return f"{summary}\n\nRelevant details:\n- " + "\n- ".join(context)
        return summary

    def _pricing_answer(self) -> str:
        plans = []
        for plan in self.data["plans"]:
            detail_parts = [plan["video_limit"], plan["resolution"]]
            if plan["features"]:
                detail_parts.append(", ".join(plan["features"]))
            plans.append(f"- {plan['name']}: {plan['price']}, " + ", ".join(detail_parts))

        policies = [
            "- No refunds after 7 days",
            "- 24/7 support is available only on the Pro plan",
        ]
        return "AutoStream pricing:\n" + "\n".join(plans + ["Policy notes:"] + policies)

    def _features_answer(self) -> str:
        basic, pro = self.data["plans"]
        return (
            "AutoStream offers two plans.\n"
            f"- {basic['name']}: {basic['video_limit']}, {basic['resolution']}\n"
            f"- {pro['name']}: {pro['video_limit']}, {pro['resolution']}, "
            f"{', '.join(pro['features'])}\n"
            "24/7 support is available only on the Pro plan."
        )
