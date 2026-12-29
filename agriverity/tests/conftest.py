"""Shared pytest fixtures using an isolated temporary SQLite database."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_uploads = tempfile.mkdtemp(prefix="agriverity_uploads_")
os.environ["DATABASE_URL"] = "sqlite:///" + _tmp_db.name
os.environ["UPLOADS_DIR"] = _tmp_uploads
os.environ["AUTH_ENABLED"] = "false"
os.environ["STELLAR_ENABLED"] = "false"

from app.db import init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.integrations import stellar  # noqa: E402

init_db()
stellar.seed_default_assets_and_anchors()


@pytest.fixture(scope="session")
def client() -> TestClient:
    return TestClient(app)
