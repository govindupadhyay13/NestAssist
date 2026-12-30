from unittest.mock import patch
import pymupdf
from fastapi.testclient import TestClient
from app.main import app
from app.schemas.chat import SourceReference
from app.services.financial_tools import (
    calculate_asset_allocation,
    calculate_expense_trends,
    calculate_monthly_expenses,
    calculate_monthly_savings,
    calculate_net_worth,
    calculate_total_assets,
    calculate_total_liabilities,
    get_upcoming_obligations,
)
from app.services.gemini_service import GeminiStructuredOutput


def _make_pdf_bytes(text: str) -> bytes:
    pdf = pymupdf.open()
    try:
        if text:
            page = pdf.new_page()
            page.insert_text((50, 60), text, fontsize=11)
        else:
            pdf.new_page()
        return pdf.tobytes()
    finally:
        pdf.close()


def test_health_endpoint():
    with TestClient(app) as client:
        res = client.get("/api/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "ok"
        assert "gemini_model" in data


def test_dashboard_and_financial_data_consistency():
    with TestClient(app) as client:
        overview = client.get("/api/dashboard/overview").json()
        portfolio = client.get("/api/dashboard/portfolio").json()
        expenses = client.get("/api/dashboard/expenses").json()

        assert overview["total_assets"] == portfolio["total_assets"] == 3400000.0
        assert overview["total_liabilities"] == portfolio["total_liabilities"] == 2500000.0
        assert overview["total_net_worth"] == portfolio["net_worth"] == 900000.0
        assert overview["monthly_savings"] == 142900.0
        assert len(expenses["monthly_records"]) == 6
        assert len(calculate_asset_allocation()) == 5
        assert calculate_monthly_expenses()["latest_total"] == 87100.0
        assert calculate_monthly_savings()["monthly_savings"] == 142900.0
        assert len(calculate_expense_trends()["category_totals"]) == 7
        assert len(get_upcoming_obligations()) == 3


def test_pdf_upload_safety_duplicate_malformed_empty_and_size():
    with TestClient(app) as client:
        # 1. Non-PDF rejection
        bad_ext = client.post(
            "/api/documents/upload",
            files={"file": ("notes.txt", b"hello", "text/plain")},
        )
        assert bad_ext.status_code == 400

        # 2. Malformed PDF rejection (valid extension + header, corrupt body)
        malformed = client.post(
            "/api/documents/upload",
            files={"file": ("corrupt.pdf", b"%PDF-1.4\nnot-valid-pdf-xref", "application/pdf")},
        )
        assert malformed.status_code == 400

        # 3. Empty-text PDF rejection
        empty_pdf = _make_pdf_bytes("")
        empty_res = client.post(
            "/api/documents/upload",
            files={"file": ("blank.pdf", empty_pdf, "application/pdf")},
        )
        assert empty_res.status_code == 400

        # 4. Size limit enforcement during reading
        with patch("app.config.settings.max_upload_size_mb", 0):
            oversized = client.post(
                "/api/documents/upload",
                files={"file": ("big.pdf", _make_pdf_bytes("Some text"), "application/pdf")},
            )
            assert oversized.status_code == 413

        # 5. Duplicate filenames stored safely with unique IDs & preserved display name
        pdf_bytes = _make_pdf_bytes("Sharma Family PPF Statement 2026: Balance INR 300000.")
        up1 = client.post(
            "/api/documents/upload",
            files={"file": ("Duplicate_Test.pdf", pdf_bytes, "application/pdf")},
            data={"category": "Investments"},
        )
        up2 = client.post(
            "/api/documents/upload",
            files={"file": ("Duplicate_Test.pdf", pdf_bytes, "application/pdf")},
            data={"category": "Investments"},
        )
        assert up1.status_code == 200
        assert up2.status_code == 200
        assert up1.json()["document"]["document_id"] != up2.json()["document"]["document_id"]
        assert up1.json()["document"]["document_name"] == "Duplicate_Test.pdf"
        assert up2.json()["document"]["document_name"] == "Duplicate_Test.pdf"


def test_unsupported_questions_abstain_without_calling_gemini():
    with TestClient(app) as client:
        # Even without GEMINI_API_KEY, evidence gating should abstain cleanly with 200
        with patch("app.config.settings.gemini_api_key", ""):
            res1 = client.post(
                "/api/chat",
                json={"message": "When does our health insurance policy expire?"},
            )
            assert res1.status_code == 200
            b1 = res1.json()
            assert b1["confidence"] == "low"
            assert b1["sources"] == []
            assert b1["retrieval_metadata"]["abstention_triggered"] is True

            res2 = client.post(
                "/api/chat",
                json={"message": "What is our cryptocurrency portfolio balance?"},
            )
            assert res2.status_code == 200
            assert res2.json()["retrieval_metadata"]["abstention_triggered"] is True


def test_gemini_missing_key_and_gemini_failure_return_503():
    with TestClient(app) as client:
        with patch("app.config.settings.gemini_api_key", ""):
            res = client.post(
                "/api/chat",
                json={"message": "What is our current net worth?"},
            )
            assert res.status_code == 503

        with patch("app.config.settings.gemini_api_key", "fake-key"):
            with patch(
                "app.services.gemini_service.genai.Client",
                side_effect=RuntimeError("Upstream network timeout"),
            ):
                res_err = client.post(
                    "/api/chat",
                    json={"message": "What is our current net worth?"},
                )
                assert res_err.status_code == 503


def test_citation_validation_and_numerical_mismatch_detection():
    with TestClient(app) as client:
        # Return 1 valid citation + 1 manufactured citation + wrong net worth number (500000 vs 900000)
        bad_output = GeminiStructuredOutput(
            answer="Your net worth is INR 5,00,000.",
            confidence="high",
            sources=[
                SourceReference(
                    document_name="Family_Financial_Summary.pdf",
                    page_number=1,
                    excerpt="Total Net Worth: INR 9,00,000.",
                ),
                SourceReference(
                    document_name="Hallucinated_Doc.pdf",
                    page_number=99,
                    excerpt="Fake excerpt.",
                ),
            ],
            limitations=[],
        )
        with patch(
            "app.services.gemini_service.gemini_service.generate_grounded_response",
            return_value=bad_output,
        ):
            res = client.post(
                "/api/chat",
                json={"message": "What is our current net worth?"},
            )
            assert res.status_code == 200
            body = res.json()
            # Manufactured citation stripped; valid one retained
            assert [s["document_name"] for s in body["sources"]] == ["Family_Financial_Summary.pdf"]
            # Confidence downgraded due to numerical mismatch
            assert body["confidence"] == "low"
            assert any("Numerical verification warning" in lim for lim in body["limitations"])
            assert any("unverified citation" in lim for lim in body["limitations"])


def test_conversation_isolation():
    with TestClient(app) as client:
        mocked_output = GeminiStructuredOutput(
            answer="Your family's current net worth is INR 9,00,000.",
            confidence="high",
            sources=[
                SourceReference(
                    document_name="Family_Financial_Summary.pdf",
                    page_number=1,
                    excerpt="Total Net Worth: INR 9,00,000.",
                )
            ],
            limitations=[],
        )
        with patch(
            "app.services.gemini_service.gemini_service.generate_grounded_response",
            return_value=mocked_output,
        ):
            r1 = client.post(
                "/api/chat",
                json={"message": "What is our current net worth?", "conversation_id": "conv-alpha"},
            )
            assert r1.status_code == 200
            assert r1.json()["conversation_id"] == "conv-alpha"

        h_alpha = client.get("/api/chat/history/conv-alpha").json()
        h_beta = client.get("/api/chat/history/conv-beta").json()
        assert len(h_alpha) == 2
        assert len(h_beta) == 0


def test_evaluation_metrics_and_cases():
    with TestClient(app) as client:
        res = client.post("/api/evaluation/run")
        assert res.status_code == 200
        report = res.json()
        assert report["total_cases"] == 14
        assert report["deterministic_calculation_accuracy"] == 1.0
        assert report["citation_validity_rate"] == 1.0
        assert report["unsupported_query_abstention_accuracy"] == 1.0
        assert report["retrieval_expected_source_recall"] >= 0.8
        assert report["retrieval_precision"] > 0.0
        assert report["grounded_answer_correctness"] >= 0.8
