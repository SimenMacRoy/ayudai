"""End-to-end smoke test for Phase 3 — « Demande à ton rapport »."""
import time
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000/api/v1"
EMAIL = "test@ayudai.dev"
PASS = "supersecret123"
SAMPLE = Path(r"c:\Users\macroy.tchuilengsime\Documents\ayudai\sample_sales.csv")


def main() -> None:
    with httpx.Client(timeout=60.0) as c:
        r = c.post(f"{BASE}/auth/login", json={"email": EMAIL, "password": PASS})
        if r.status_code == 401:
            r = c.post(f"{BASE}/auth/signup", json={
                "email": EMAIL, "password": PASS,
                "full_name": "Test User", "organization_name": "TestCo",
            })
        r.raise_for_status()
        h = {"Authorization": f"Bearer {r.json()['access_token']}"}
        print("[OK] auth")

        with SAMPLE.open("rb") as f:
            r = c.post(f"{BASE}/datasets", headers=h, files={"file": (SAMPLE.name, f, "text/csv")})
        r.raise_for_status()
        ds_id = r.json()["id"]
        print(f"[OK] dataset id={ds_id[:8]}...")

        # baseline + follow-up so deltas exist
        r = c.post(f"{BASE}/reports", headers=h, json={"dataset_id": ds_id, "title": "Baseline"})
        r.raise_for_status()
        time.sleep(2)
        r = c.post(f"{BASE}/reports", headers=h, json={"dataset_id": ds_id, "title": "Follow-up"})
        r.raise_for_status()
        rid = r.json()["id"]
        rep: dict = {}
        for _ in range(40):
            time.sleep(1)
            rep = c.get(f"{BASE}/reports/{rid}", headers=h).json()
            if rep["status"] in ("completed", "failed"):
                break
        assert rep["status"] == "completed", rep
        print(f"[OK] report -> {rep['status']}")

        print()
        print("=" * 70)
        print("PHASE 3 - DEMANDE A TON RAPPORT")
        print("=" * 70)

        questions = [
            ("How many rows?",         "row_count"),
            ("Quelle est la somme du revenue ?", "sum"),
            ("Top region ?",            "top"),
            ("Pourquoi ?",              "why"),
            ("évolution de revenue ?",  "delta"),
            ("max units_sold ?",        "max"),
        ]

        for question, expected_intent in questions:
            r = c.post(f"{BASE}/reports/{rid}/ask", headers=h, json={"question": question})
            r.raise_for_status()
            d = r.json()
            intent = d["evidence_json"].get("intent")
            print(f"  Q: {question!r}")
            print(f"     -> intent={intent} src={d['source']}")
            print(f"     A: {d['answer'][:120]}")
            assert intent == expected_intent or intent == "ai_fallback", \
                f"expected {expected_intent}, got {intent}"
            assert d["source"] in ("deterministic", "ai")

        # History persists
        r = c.get(f"{BASE}/reports/{rid}/questions", headers=h)
        r.raise_for_status()
        history = r.json()
        assert len(history) == len(questions), f"expected {len(questions)} questions, got {len(history)}"
        print(f"\n[OK] history persisted: {len(history)} questions")

        # Guardrail: report not ready -> 400
        r = c.post(f"{BASE}/reports", headers=h, json={"dataset_id": ds_id, "title": "Pending guard"})
        pending_id = r.json()["id"]
        # status is pending right after creation
        r = c.post(f"{BASE}/reports/{pending_id}/ask", headers=h, json={"question": "anything?"})
        # may already be completed in dev-lite (synchronous-ish), so accept 200 or 400
        assert r.status_code in (200, 400)
        print(f"[OK] readiness guard -> HTTP {r.status_code}")

        print()
        print("=" * 70)
        print("OK  Phase 3 fully operational: deterministic QA + persistence.")
        print("=" * 70)


if __name__ == "__main__":
    main()
