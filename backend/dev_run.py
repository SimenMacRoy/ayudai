"""Dev launcher: create SQLite tables (skip Alembic) then run uvicorn."""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Ensure CWD is backend/ so the .env file is loaded.
HERE = Path(__file__).resolve().parent
os.chdir(HERE)
sys.path.insert(0, str(HERE))

from app.db.base import Base  # noqa: E402
from app.db.session import engine  # noqa: E402
from app import models  # noqa: F401, E402  registers all tables


def main() -> None:
    Base.metadata.create_all(bind=engine)
    print("[dev] DB schema ensured.")
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False)


if __name__ == "__main__":
    main()
