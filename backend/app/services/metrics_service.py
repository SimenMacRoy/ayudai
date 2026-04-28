"""Deterministic metric computation from a dataset's parsed DataFrame."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


def _read(path: str) -> pd.DataFrame:
    p = Path(path)
    if p.suffix.lower() == ".csv":
        return pd.read_csv(p)
    return pd.read_excel(p)


def compute_metrics(storage_path: str) -> dict[str, Any]:
    """Compute a deterministic, JSON-serializable metrics summary.

    Numbers are computed here, never by the LLM.
    """
    df = _read(storage_path)
    rows, cols = int(len(df)), int(len(df.columns))

    numeric = df.select_dtypes(include="number")
    numeric_summary: dict[str, dict[str, float]] = {}
    for c in numeric.columns:
        s = numeric[c].dropna()
        if s.empty:
            continue
        numeric_summary[str(c)] = {
            "min": float(s.min()),
            "max": float(s.max()),
            "mean": float(s.mean()),
            "median": float(s.median()),
            "sum": float(s.sum()),
            "stddev": float(s.std(ddof=0)) if len(s) > 1 else 0.0,
        }

    categorical = df.select_dtypes(include=["object", "category", "bool"])
    top_categories: dict[str, list[dict[str, Any]]] = {}
    for c in categorical.columns:
        vc = df[c].astype("string").value_counts(dropna=True).head(5)
        top_categories[str(c)] = [
            {"value": str(idx), "count": int(cnt)} for idx, cnt in vc.items()
        ]

    null_counts = {str(c): int(df[c].isna().sum()) for c in df.columns}

    # Time-series detection: first column parseable as datetime
    time_series: dict[str, Any] | None = None
    for c in df.columns:
        try:
            ts = pd.to_datetime(df[c], errors="raise")
            if ts.notna().sum() < max(5, rows * 0.5):
                continue
            grouped = ts.dt.to_period("D").value_counts().sort_index()
            time_series = {
                "column": str(c),
                "granularity": "day",
                "points": [{"date": str(idx), "count": int(v)} for idx, v in grouped.head(60).items()],
            }
            break
        except Exception:  # noqa: BLE001
            continue

    return {
        "row_count": rows,
        "column_count": cols,
        "columns": [str(c) for c in df.columns],
        "null_counts": null_counts,
        "numeric_summary": numeric_summary,
        "top_categories": top_categories,
        "time_series": time_series,
    }
