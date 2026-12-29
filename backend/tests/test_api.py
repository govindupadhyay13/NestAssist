from unittest.mock import patch
import fitz
from fastapi.testclient import TestClient
from app.main import app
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
from app.schemas.chat import SourceReference


def test_health_endpoint():
    with TestClient(app) as client:
        res = client.get("/api/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "ok"
        assert "gemini_model" in data


def test_dashboard_endpoints():
    with TestClient(app) as client:
        overview = client.get("/api/dashboard/overview")
        assert overview.status_code == 200
        data = overview.json()
        assert data["total_assets"] == 3400000.0
        assert data["total_liabilities"] == 2500000.0
        assert data["total_net_worth"] == 900000.0
        assert len(data["insights"]) == 3

        expenses = client.get("/api/dashboard/expenses")
        assert expenses.status_code == 200
        assert len(expenses.json()["monthly_records"]) == 6

        portfolio = client.get("/api/dashboard/portfolio")
        assert portfolio.status_code == 200
        assert portfolio.json()["net_worth"] == 900000.0


def test_deterministic_financial_tools():
    assert float(calculate_total_assets()) == 3400000.0
    assert float(calculate_total_liabilities()) == 2500000.0
    assert float(calculate_net_worth()) == 900000.0
    assert len(calculate_asset_allocation()) == 5
    assert calculate_monthly_expenses()["latest_total"] == 87100.0
    assert calculate_monthly_savings()["monthly_savings"] == 142900.0
    assert len(calculate_expense_trends()["category_totals"]) == 7
    assert len(get_upcoming_obligations()) == 3


def test_documents_list_and_pdf_upload():
    with TestClient(app) as client:
        res = client.get("/api/documents")
        assert res.status_code == 200
        assert len(res.json()["documents"]) >= 4

        # Reject non-PDF
        bad = client.post(
            "/api/documents/upload",
            files={"file": ("notes.txt", b"hello", "text/plain")},
        )
        assert bad.status_code == 400

        # Accept valid PDF
        pdf = fitz.open()
        page = pdf.new_page()
        page.insert_text((50, 60), "Sharma Family PPF Statement 2026: Balance INR 300000.")
        pdf_bytes = pdf.tobytes()
        pdf.close()

        good = client.post(
            "/api/documents/upload",
            files={"file": ("PPF_Test_Upload.pdf", pdf_bytes, "application/pdf")},
            data={"category": "Investments"},
        )
        assert good.status_code == 200
        assert good.json()["document"]["chunk_count"] >= 1


def test_evaluation_endpoint():
    with TestClient(app) as client:
        res = client.post("/api/evaluation/run")
        assert res.status_code == 200
        report = res.json()
        assert report["total_cases"] >= 10
        assert report["calculation_test_accuracy"] == 1.0
        assert report["retrieval_hit_rate"] >= 0.7


def test_chat_returns_503_without_api_key_and_200_with_mocked_gemini():
    with TestClient(app) as client:
        with patch("app.config.settings.gemini_api_key", ""):
            res_unavail = client.post(
                "/api/chat",
                json={"message": "What is our current net worth?"},
            )
            assert res_unavail.status_code == 503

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
            res_ok = client.post(
                "/api/chat",
                json={"message": "What is our current net worth?"},
            )
            assert res_ok.status_code == 200
            body = res_ok.json()
            assert body["confidence"] == "high"
            assert len(body["sources"]) >= 1
            assert "calculate_net_worth" in body["retrieval_metadata"]["used_tools"]
