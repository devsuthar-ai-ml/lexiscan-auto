from fastapi.testclient import TestClient

from src.api import app


def _build_minimal_pdf(text: str) -> bytes:
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET".encode("latin-1", errors="ignore")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
        b"4 0 obj\n<< /Length %d >>\nstream\n%s\nendstream\nendobj\n" % (len(stream), stream),
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]

    header = b"%PDF-1.4\n"
    body = b""
    offsets = [0]
    for obj in objects:
        offsets.append(len(header) + len(body))
        body += obj

    xref_pos = len(header) + len(body)
    xref = [b"xref\n0 6\n", b"0000000000 65535 f \n"]
    for i in range(1, 6):
        xref.append(f"{offsets[i]:010d} 00000 n \n".encode("ascii"))
    trailer = (
        b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n"
        + str(xref_pos).encode("ascii")
        + b"\n%%EOF\n"
    )

    return header + body + b"".join(xref) + trailer


def test_extract_pipeline_returns_expected_keys():
    client = TestClient(app)

    contract_text = (
        "This agreement is made between ABC Corp and XYZ Ltd on Jan 10, 2024 "
        "for $50,000. Either party may terminate this agreement with 30 days written notice."
    )
    pdf_bytes = _build_minimal_pdf(contract_text)

    response = client.post(
        "/extract",
        files={"file": ("contract.pdf", pdf_bytes, "application/pdf")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert "party_names" in payload
    assert "dates" in payload
    assert "amounts" in payload
    assert "termination_clauses" in payload
    assert "metadata" in payload
    assert payload["metadata"]["filename"] == "contract.pdf"
    assert payload["metadata"]["text_source"] in {"native_pdf", "ocr"}


def test_web_ui_route_serves_html():
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "LexiScan Auto" in response.text


def test_health_and_model_info_endpoints():
    client = TestClient(app)

    health = client.get("/health")
    assert health.status_code == 200
    health_payload = health.json()
    assert health_payload["status"] == "ok"
    assert "dependencies" in health_payload

    model = client.get("/model/info")
    assert model.status_code == 200
    model_payload = model.json()
    assert "model_loaded" in model_payload
    assert "fallback_mode" in model_payload


def test_extract_rejects_non_pdf_files():
    client = TestClient(app)
    response = client.post(
        "/extract",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 400
