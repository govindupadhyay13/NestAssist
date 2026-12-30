import json
import re
from typing import Literal
from google import genai
from google.genai import types
from pydantic import BaseModel, Field, ValidationError
from app.config import settings
from app.schemas.chat import SourceReference


SYSTEM_PROMPT = """You are NestAssist, an AI financial information assistant.

You explain a family's financial records using supplied evidence.

You must:
- Only use retrieved context and verified financial tool outputs.
- Never fabricate financial values.
- Never invent insurance details or dates.
- Distinguish facts from estimates.
- Explain calculations in understandable language.
- Cite the supplied source documents.
- Clearly identify missing information.
- Avoid claiming to be a licensed financial advisor.
- Never make guaranteed-return claims.
- Never recommend a specific investment purchase or sale.
- Never ask for bank passwords, OTPs or credentials."""


class GeminiUnavailableError(RuntimeError):
    """Raised when Gemini API is unconfigured or unreachable."""


class GeminiStructuredOutput(BaseModel):
    answer: str
    confidence: Literal["high", "medium", "low"]
    sources: list[SourceReference] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class GeminiService:
    """Calls Gemini via the official google-genai SDK with strict evidence validation."""

    def generate_grounded_response(
        self,
        user_message: str,
        query_category: str,
        retrieved_chunks: list[dict],
        tool_results: dict,
        conversation_history: list[dict] | None = None,
    ) -> GeminiStructuredOutput:
        if not settings.has_gemini_key:
            raise GeminiUnavailableError(
                "GEMINI_API_KEY is not configured. Please set GEMINI_API_KEY in backend/.env."
            )

        context_payload = {
            "query_category": query_category,
            "retrieved_chunks": [
                {
                    "document_name": c["document_name"],
                    "page_number": c["page_number"],
                    "similarity": c["similarity"],
                    "excerpt": c["text"][:400],
                }
                for c in retrieved_chunks
            ],
            "verified_financial_tool_outputs": tool_results,
            "conversational_context_only_not_evidence": (conversation_history or [])[-4:],
        }

        prompt = (
            "Answer the user's question using ONLY retrieved_chunks and verified_financial_tool_outputs.\n"
            "Do NOT treat conversational_context_only_not_evidence as factual financial evidence.\n"
            "Return valid JSON matching this schema:\n"
            '{"answer": "string", "confidence": "high|medium|low", '
            '"sources": [{"document_name": "string", "page_number": 1, "excerpt": "string"}], '
            '"limitations": ["string"]}\n\n'
            "If the supplied evidence does not contain the requested information, set confidence to 'low', "
            "state clearly that the information is unavailable in the current records, and list what is missing in limitations.\n\n"
            f"SUPPLIED EVIDENCE:\n{json.dumps(context_payload, indent=2)}\n\n"
            f"USER QUESTION: {user_message}"
        )

        try:
            client = genai.Client(api_key=settings.gemini_api_key)
            response = client.models.generate_content(
                model=settings.gemini_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    temperature=0.1,
                ),
            )
            raw_text = response.text or ""
            parsed = GeminiStructuredOutput.model_validate_json(raw_text)
        except ValidationError as exc:
            raise GeminiUnavailableError(
                f"Gemini returned an invalid response schema: {exc}"
            ) from exc
        except Exception as exc:
            raise GeminiUnavailableError(
                f"Gemini service error: {exc}"
            ) from exc

        return self.validate_and_ground_response(parsed, retrieved_chunks, tool_results)

    @staticmethod
    def validate_and_ground_response(
        output: GeminiStructuredOutput,
        retrieved_chunks: list[dict],
        tool_results: dict,
    ) -> GeminiStructuredOutput:
        """Validate citations against retrieved chunks and verify numerical consistency."""
        valid_pairs = {
            (c["document_name"], int(c["page_number"])): c for c in retrieved_chunks
        }
        limitations = list(output.limitations)
        validated_sources: list[SourceReference] = []
        rejected_citations = 0

        for src in output.sources:
            key = (src.document_name, int(src.page_number))
            if key in valid_pairs:
                validated_sources.append(src)
            else:
                rejected_citations += 1

        if rejected_citations > 0:
            limitations.append(
                f"Removed {rejected_citations} unverified citation(s) not present in retrieved evidence."
            )

        confidence = output.confidence
        # Confidence label alone is not proof of correctness: downgrade if no evidence backs it
        if not validated_sources and not tool_results and confidence == "high":
            confidence = "low"
            limitations.append("Confidence downgraded because no verified sources or tool outputs support the answer.")

        # Verify numerical values against deterministic tool outputs when present
        if tool_results:
            mismatch_notes = GeminiService._check_numerical_consistency(
                output.answer, tool_results
            )
            if mismatch_notes:
                confidence = "low"
                limitations.extend(mismatch_notes)

        return GeminiStructuredOutput(
            answer=output.answer,
            confidence=confidence,
            sources=validated_sources,
            limitations=list(dict.fromkeys(limitations)),
        )

    @staticmethod
    def _check_numerical_consistency(answer: str, tool_results: dict) -> list[str]:
        """Verify that key deterministic totals mentioned in answer match tool_results."""
        notes: list[str] = []
        normalized_answer = answer.replace(",", "")
        key_checks = [
            ("net_worth_inr", "net worth"),
            ("total_assets_inr", "total assets"),
            ("total_liabilities_inr", "total liabilities"),
            ("total_investments_inr", "total investments"),
        ]
        # Extract standalone numbers (>= 4 digits) from the answer
        answer_numbers = {
            float(m) for m in re.findall(r"\b\d{4,}(?:\.\d+)?\b", normalized_answer)
        }
        if not answer_numbers:
            return notes

        for key, label in key_checks:
            if key in tool_results and label in answer.lower():
                expected = float(tool_results[key])
                # Check if expected appears in answer_numbers (within 1 INR tolerance)
                if not any(abs(num - expected) <= 1.0 for num in answer_numbers):
                    notes.append(
                        f"Numerical verification warning: answer's {label} figure did not match "
                        f"deterministic value INR {expected:,.0f}."
                    )
        return notes


gemini_service = GeminiService()
