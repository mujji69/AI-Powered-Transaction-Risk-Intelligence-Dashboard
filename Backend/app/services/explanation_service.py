import os
from typing import Any

from openai import OpenAI


class ExplanationService:
    def __init__(self) -> None:
        self.api_key = os.getenv("OPENAI_API_KEY", "")
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.client = OpenAI(api_key=self.api_key) if self.api_key else None

    def _fallback_explanation(self, tx: dict[str, Any], reasons: list[str], status: str) -> str:
        if not reasons:
            return (
                f"Transaction classified as {status} based on anomaly score and behavior pattern."
            )
        reason_text = ", ".join(reasons)
        return (
            f"This transaction is marked as {status} because {reason_text}. "
            "Recommended action: review account behavior and validate customer intent."
        )

    def generate(self, tx: dict[str, Any], reasons: list[str], status: str, risk_score: float) -> str:
        if status == "normal":
            return "No significant anomaly indicators detected."

        if not self.client:
            return self._fallback_explanation(tx, reasons, status)

        prompt = (
            "You are a banking fraud analyst assistant. "
            "Write a concise explanation (2-3 sentences) for operations staff. "
            "Use plain English and include recommended next action.\n\n"
            f"Transaction: {tx}\n"
            f"Status: {status}\n"
            f"Risk score: {risk_score}\n"
            f"Detected reasons: {reasons}\n"
        )
        try:
            response = self.client.responses.create(
                model=self.model,
                input=prompt,
                temperature=0.2,
                max_output_tokens=140,
            )
            return response.output_text.strip()
        except Exception:
            return self._fallback_explanation(tx, reasons, status)
