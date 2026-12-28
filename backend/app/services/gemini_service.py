import json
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
    """Calls Gemini via the official google-genai SDK with structured JSON validation."""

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
            "recent_conversation_turns": (conversation_history or [])[-4:],
        }

        prompt = (
            "Answer the user's question using ONLY the supplied evidence below.\n"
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
            return parsed
        except ValidationError as exc:
            raise GeminiUnavailableError(
                f"Gemini returned an invalid response schema: {exc}"
            ) from exc
        except Exception as exc:
            raise GeminiUnavailableError(
                f"Gemini service error: {exc}"
            ) from exc


gemini_service = GeminiService()
