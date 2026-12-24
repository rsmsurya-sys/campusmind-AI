"""
End-to-end API & RAG Pipeline test script for CampusMind AI (Mahendra College of Engineering).

Run against a running local server (default: http://127.0.0.1:8000):
    python tests/test_api.py
"""

import os
import sys
from pathlib import Path

import httpx

BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "MCE")


def run_tests() -> None:
    client = httpx.Client(base_url=BASE_URL, timeout=30.0)
    passed = 0

    def check(name: str, condition: bool, detail: str = "") -> None:
        nonlocal passed
        if not condition:
            print(f"[FAIL] {name}: {detail}")
            sys.exit(1)
        passed += 1
        print(f"[PASS] {name}" + (f" — {detail}" if detail else ""))

    # 1. Health, KB summary, single-server UI & security headers
    r = client.get("/health")
    check("GET /health returns 200", r.status_code == 200, str(r.text))
    check("Security header X-Content-Type-Options present", r.headers.get("x-content-type-options") == "nosniff")
    check("Timing header X-Process-Time-Ms present", "x-process-time-ms" in r.headers)
    health = r.json()
    check("Health database_ok", health["database_ok"] is True)
    check("Knowledge base has indexed chunks", health["chunks_indexed"] > 0, f"chunks={health['chunks_indexed']}")

    r = client.get("/kb/summary")
    check("GET /kb/summary returns 200", r.status_code == 200 and len(r.json()["categories"]) >= 7)

    r = client.get("/")
    check("GET / serves CampusMind AI frontend", r.status_code == 200 and "Mahendra College of Engineering" in r.text)

    r = client.get("/favicon.ico")
    check("GET /favicon.ico returns 200/204 (no 404)", r.status_code in (200, 204))

    # 2. Admin login (ID + password)
    r = client.post("/admin/login", json={"username": ADMIN_USERNAME, "password": "wrong"})
    check("POST /admin/login rejects wrong password", r.status_code == 401)
    r = client.post("/admin/login", json={"username": "wronguser", "password": ADMIN_PASSWORD})
    check("POST /admin/login rejects wrong username", r.status_code == 401)
    r = client.post("/admin/login", json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD})
    check("POST /admin/login accepts valid ID/password", r.status_code == 200)
    token = r.json()["access_token"]
    auth_headers = {"Authorization": f"Bearer {token}"}

    # 3. Admin endpoint protection with Bearer token
    r = client.get("/documents")
    check("GET /documents without auth returns 401", r.status_code == 401)
    r = client.get("/documents", headers={"Authorization": "Bearer invalid-token"})
    check("GET /documents with invalid token returns 401", r.status_code == 401)
    r = client.get("/documents", headers=auth_headers)
    check("GET /documents with valid token returns 200", r.status_code == 200, f"docs={len(r.json())}")

    # 4. Upload validation (reject non-PDF and fake PDF magic bytes)
    r = client.post(
        "/upload",
        headers=auth_headers,
        files={"file": ("notes.txt", b"hello world", "text/plain")},
        data={"category": "General enquiry"},
    )
    check("POST /upload rejects non-PDF", r.status_code == 400)

    r = client.post(
        "/upload",
        headers=auth_headers,
        files={"file": ("fake.pdf", b"not actually a pdf", "application/pdf")},
        data={"category": "General enquiry"},
    )
    check("POST /upload rejects invalid PDF header", r.status_code == 400)

    # 5. Chat — Mahendra College of Engineering branding check
    r = client.post("/chat", json={"query": "Tell me about Mahendra College of Engineering address", "language": "en"})
    mce = r.json()
    check("MCE college info query found", mce["found"] is True, mce["category"])
    check("MCE answer mentions Mahendra College of Engineering", "Mahendra College of Engineering" in mce["answer"])

    # 6. Chat — English Examination query
    r = client.post("/chat", json={"query": "When do the odd semester theory exams start?", "language": "en"})
    exam = r.json()
    check("Exam query routed correctly", exam["category"] == "Examination", exam["category"])
    check("Exam query found grounded answer", exam["found"] is True, f"top_score={exam['trace']['top_score']}")
    check("Exam answer cites sources", len(exam["sources"]) >= 1, exam["sources"][0]["document_name"])
    check("Exam answer includes Jan 18, 2027", "January 18, 2027" in exam["answer"] or "Jan 18" in exam["answer"])

    # 7. Chat — English Attendance query
    r = client.post("/chat", json={"query": "What is the minimum attendance percentage and condonation fee?", "language": "en"})
    att = r.json()
    check("Attendance query routed correctly", att["category"] == "Attendance", att["category"])
    check("Attendance query found answer", att["found"] is True)
    check("Attendance answer cites 75%", "75%" in att["answer"])

    # 8. Chat — Tamil query (auto detect)
    r = client.post("/chat", json={"query": "தேர்வு அட்டவணை எப்போது தொடங்குகிறது?", "language": "auto"})
    ta = r.json()
    check("POST /chat (Tamil) returns 200", r.status_code == 200)
    check("Tamil language auto-detected", ta["language"] == "ta", ta["language"])
    check("Tamil exam query routed to Examination", ta["category"] == "Examination", ta["category"])
    check("Tamil exam query retrieves sources", ta["found"] is True and len(ta["sources"]) >= 1, f"score={ta['trace']['top_score']}")

    # 9. Chat — Unknown / out-of-scope query must NOT hallucinate
    r = client.post("/chat", json={"query": "What is the recipe for chocolate cake on Mars?", "language": "en"})
    unk = r.json()
    check("Out-of-scope query returns found=False", unk["found"] is False, f"top_score={unk['trace']['top_score']}")
    check("Out-of-scope query suggests ticket", unk["suggest_ticket"] is True)

    # 10. Ticket lifecycle: POST /tickets -> GET /tickets/{id} -> GET /tickets -> PATCH /tickets/{id}
    r = client.post(
        "/tickets",
        json={
            "student_name": "Arjun Kumar (Demo)",
            "student_email": "demo.student@mce-demo.edu.in",
            "department": "B.Tech AI & DS",
            "category": "Fees",
            "language": "en",
            "question": "Can I pay my semester fee in two installments? (Automated test)",
        },
    )
    check("POST /tickets returns 201", r.status_code == 201, r.text)
    ticket = r.json()
    tid = ticket["ticket_id"]
    check("Ticket ID generated", tid.startswith("CM-"), tid)
    check("Ticket initial status is Open", ticket["status"] == "Open")

    r = client.get(f"/tickets/{tid}")
    check("GET /tickets/{id} returns ticket", r.status_code == 200 and r.json()["ticket_id"] == tid)

    r = client.get("/tickets")
    check("GET /tickets without auth returns 401", r.status_code == 401)

    r = client.get("/tickets", headers=auth_headers)
    check("GET /tickets with token returns 200", r.status_code == 200)
    check("Created ticket appears in admin list", any(t["ticket_id"] == tid for t in r.json()))

    r = client.patch(
        f"/tickets/{tid}",
        headers=auth_headers,
        json={"status": "Resolved", "admin_response": "Please submit an application at Room A-202."},
    )
    check("PATCH /tickets/{id} updates status", r.status_code == 200 and r.json()["status"] == "Resolved")

    # 11. Upload + Index + Delete real PDF via API
    sample_pdf = Path(__file__).resolve().parent.parent / "knowledge_base" / "college_info_and_circulars.pdf"
    if sample_pdf.exists():
        with sample_pdf.open("rb") as fh:
            r = client.post(
                "/upload",
                headers=auth_headers,
                files={"file": ("api_test_circular.pdf", fh.read(), "application/pdf")},
                data={"category": "General enquiry"},
            )
        check("POST /upload indexes real PDF", r.status_code == 201, r.text)
        doc_id = r.json()["doc_id"]
        check("Uploaded PDF produced chunks", r.json()["chunks_indexed"] > 0)

        r = client.delete(f"/documents/{doc_id}", headers=auth_headers)
        check("DELETE /documents/{doc_id} cleans up test PDF", r.status_code == 200)

    # 12. Admin analytics check
    r = client.get("/admin/analytics")
    check("GET /admin/analytics without auth returns 401", r.status_code == 401)
    r = client.get("/admin/analytics", headers=auth_headers)
    check("GET /admin/analytics with token returns stats", r.status_code == 200 and r.json()["total_queries"] >= 1, str(r.json()))

    # 13. Logout invalidates token
    r = client.post("/admin/logout", headers=auth_headers)
    check("POST /admin/logout returns 200", r.status_code == 200)
    r = client.get("/documents", headers=auth_headers)
    check("Logged-out token is rejected (401)", r.status_code == 401)

    print(f"\nAll {passed} API, Auth & RAG checks passed!")


if __name__ == "__main__":
    run_tests()
