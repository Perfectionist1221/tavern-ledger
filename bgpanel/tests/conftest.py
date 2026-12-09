from pathlib import Path

import pytest

REAL_DIR = Path(__file__).parent / "fixtures" / "real"


@pytest.fixture
def real_log():
    def _get(name: str) -> Path:
        path = REAL_DIR / name
        if not path.exists():
            pytest.skip(f"real log sample missing: {name} (run scripts/fetch_fixtures.sh)")
        return path

    return _get
