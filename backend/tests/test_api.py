import os
import tempfile

os.environ["GUIDEAI_LOG"] = os.path.join(tempfile.mkdtemp(), "log.jsonl")

from fastapi.testclient import TestClient  # noqa: E402

from guideai.server import app  # noqa: E402

client = TestClient(app)


def test_full_loop():
    work = {"problem": "y = x^2 sin(3x)", "lines": ["dy/dx = 2x sin(3x) + x^2 cos(3x)"],
            "session": "s1", "problem_id": "p02", "confidence": "sure"}
    r = client.post("/api/check", json=work).json()
    assert r["status"] == "error" and r["misconception_flag"] is True
    assert r["nudge"]["text"].startswith("Line 1:") and r["lines"][0]["segments"]
    h = client.post("/api/hint", json={**work, "level": 1}).json()
    assert h["level"] == 1 and h["line"] == 0
    work["lines"] = ["dy/dx = 2x sin(3x) + 3x^2 cos(3x)"]
    assert client.post("/api/check", json=work).json()["status"] == "correct"
    s = client.get("/api/evidence", params={"session": "s1"}).json()
    assert s["problems_solved"] == 1 and s["wrong_but_sure"] == 1 and s["solved_without_high_hints"] == 1


def test_bad_question_gives_clear_message():
    r = client.post("/api/check", json={"problem": "y = ???", "lines": []})
    assert r.status_code == 400 and "couldn't read the question" in r.json()["detail"]


def test_pages_and_bank():
    assert client.get("/").status_code == 200
    assert client.get("/overlay").status_code == 200
    assert len(client.get("/api/graph", params={"problem": "y = x^2 sin(3x)"}).json()["x"]) > 100
    assert client.get("/vendor/katex/katex.min.js").status_code == 200
    assert len(client.get("/api/problems").json()) == 15
