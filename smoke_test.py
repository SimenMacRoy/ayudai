"""End-to-end smoke test for Phase 1 — actionable insights with comparison."""
import time
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000/api/v1"
EMAIL = "test@ayudai.dev"
PASS = "supersecret123"
SAMPLE = Path(r"c:\Users\macroy.tchuilengsime\Documents\ayudai\sample_sales.csv")


def main() -> None:
    with httpx.Client(timeout=30.0) as c:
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

        def run_report(title: str) -> dict:
            r = c.post(f"{BASE}/reports", headers=h, json={"dataset_id": ds_id, "title": title})
            r.raise_for_status()
            rid = r.json()["id"]
            rep: dict = {}
            for _ in range(25):
                time.sleep(1)
                rep = c.get(f"{BASE}/reports/{rid}", headers=h).json()
                if rep["status"] in ("completed", "failed"):
                    break
            print(f"[OK] {title} -> {rep['status']}")
            return rep

        rep1 = run_report("Baseline run")
        time.sleep(0.5)
        rep2 = run_report("Follow-up run")

        print()
        print("=" * 70)
        print("PHASE 1 - INSIGHTS VALIDATION")
        print("=" * 70)

        for label, rep in [("Report 1 (no baseline)", rep1), ("Report 2 (vs Report 1)", rep2)]:
            print(f"\n-- {label} --")
            s = rep.get("ai_summary_json") or {}
            actions = s.get("actions") or []
            print(f"  headline    : {s.get('headline')}")
            print(f"  actions     : {len(actions)} total")
            sev_counts: dict[str, int] = {}
            for a in actions:
                sev_counts[a["severity"]] = sev_counts.get(a["severity"], 0) + 1
            for sev, n in sev_counts.items():
                print(f"     - {sev:8s}: {n}")
            if actions:
                a0 = actions[0]
                ev = a0.get("evidence") or {}
                print(f"  top action  : [{a0['severity']}] {a0['title']}")
                print(f"     why      : {a0['why'][:110]}...")
                print(f"     evidence : cols={ev.get('columns')} metric={ev.get('metric')} "
                      f"cmp={ev.get('comparison')} delta%={ev.get('delta_pct')}")

            m = rep.get("metrics_json") or {}
            deltas = m.get("deltas") or {}
            if deltas:
                print(f"  deltas      : {list(deltas.keys())}")

        actions2 = (rep2.get("ai_summary_json") or {}).get("actions") or []
        assert len(actions2) > 0, "Report 2 must have actions"
        assert all(a.get("evidence") for a in actions2), "every action must carry evidence"
        compared = [a for a in actions2 if (a.get("evidence") or {}).get("comparison") == "vs_previous_report"]
        assert len(compared) > 0, "Report 2 must compare vs previous report"

        print()
        print("=" * 70)
        print(f"OK  All assertions passed.")
        print(f"    {len(actions2)} actions on Report 2, {len(compared)} compared vs Report 1.")
        print("=" * 70)


if __name__ == "__main__":
    main()
