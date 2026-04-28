"""End-to-end smoke test for Phase 2 — profiles + proactive alerts."""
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

        # 1. Profiles endpoint
        r = c.get(f"{BASE}/reports/profiles", headers=h)
        r.raise_for_status()
        profiles = r.json()
        keys = {p["key"] for p in profiles}
        assert {"auto", "finance", "ops", "management"} <= keys, f"missing profiles: {keys}"
        print(f"[OK] /reports/profiles -> {sorted(keys)}")

        # 2. Upload dataset
        with SAMPLE.open("rb") as f:
            r = c.post(f"{BASE}/datasets", headers=h, files={"file": (SAMPLE.name, f, "text/csv")})
        r.raise_for_status()
        ds_id = r.json()["id"]
        print(f"[OK] dataset id={ds_id[:8]}...")

        # 3. Create an alert rule that WILL fire (revenue sum > 0)
        r = c.post(f"{BASE}/alerts", headers=h, json={
            "dataset_id": ds_id,
            "name": "Revenue floor",
            "column": "revenue",
            "metric": "sum",
            "operator": "gt",
            "threshold": 0,
            "recipients": ["ops@example.com"],
            "active": True,
        })
        r.raise_for_status()
        rule_id = r.json()["id"]
        print(f"[OK] alert rule created id={rule_id[:8]}... -> sum(revenue) > 0")

        # 4. List alerts
        r = c.get(f"{BASE}/alerts", headers=h)
        r.raise_for_status()
        rules = r.json()
        assert any(rl["id"] == rule_id for rl in rules), "rule not in list"
        print(f"[OK] /alerts list -> {len(rules)} rule(s)")

        # 5. Generate a report with the FINANCE profile
        r = c.post(f"{BASE}/reports", headers=h, json={
            "dataset_id": ds_id, "title": "Finance run", "profile": "finance",
        })
        r.raise_for_status()
        rid = r.json()["id"]

        rep: dict = {}
        for _ in range(40):
            time.sleep(1)
            rep = c.get(f"{BASE}/reports/{rid}", headers=h).json()
            if rep["status"] in ("completed", "failed"):
                break
        print(f"[OK] report -> {rep['status']}")
        assert rep["status"] == "completed", f"report failed: {rep.get('error_message')}"

        print()
        print("=" * 70)
        print("PHASE 2 - PROFILES + ALERTS VALIDATION")
        print("=" * 70)

        # Profile threading
        assert rep.get("profile") == "finance", f"profile not stored: {rep.get('profile')}"
        print(f"  profile           : {rep['profile']} ✓")

        m = rep.get("metrics_json") or {}
        assert m.get("profile") == "finance", "metrics.profile should equal 'finance'"
        print(f"  metrics.profile   : {m['profile']} ✓")

        # Actions still produced
        s = rep.get("ai_summary_json") or {}
        actions = s.get("actions") or []
        print(f"  actions           : {len(actions)} total")
        assert len(actions) > 0, "expected at least one action"

        # Triggered alerts
        fired = s.get("triggered_alerts") or []
        print(f"  triggered_alerts  : {len(fired)}")
        assert len(fired) >= 1, "alert sum(revenue) > 0 must fire"
        f0 = fired[0]
        print(f"     - {f0['rule_name']}: {f0['metric']}({f0['column']}) "
              f"{f0['operator_human']} {f0['threshold']} -> {f0['value']}")
        assert f0["column"] == "revenue"
        assert f0["operator"] == "gt"
        assert float(f0["value"]) > 0

        # 6. Last triggered persisted on the rule
        r = c.get(f"{BASE}/alerts", headers=h)
        rl = next(x for x in r.json() if x["id"] == rule_id)
        assert rl["last_triggered_at"], "last_triggered_at should be set after firing"
        print(f"  rule.last_triggered_at: {rl['last_triggered_at']} ✓")

        # 7. Toggle + delete
        r = c.patch(f"{BASE}/alerts/{rule_id}", headers=h, json={"active": False})
        r.raise_for_status()
        assert r.json()["active"] is False
        r = c.delete(f"{BASE}/alerts/{rule_id}", headers=h)
        assert r.status_code == 204
        print("[OK] PATCH + DELETE on alert rule")

        print()
        print("=" * 70)
        print("OK  Phase 2 fully operational: templates + alerts + persistence.")
        print("=" * 70)


if __name__ == "__main__":
    main()
