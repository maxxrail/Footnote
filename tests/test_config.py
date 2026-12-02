"""Settings parsing."""

from __future__ import annotations

import pytest
from pydantic import SecretStr

from analyst.config import Settings


@pytest.mark.parametrize(
    "url",
    [
        "postgres://u:p@h:5432/d",
        "postgresql://u:p@h:5432/d",
        "postgresql+psycopg://u:p@h:5432/d",
    ],
)
def test_database_url_always_uses_psycopg3(url: str) -> None:
    s = Settings(_env_file=None, database_url=url)
    assert s.database_url == "postgresql+psycopg://u:p@h:5432/d"


def test_api_keys_are_split_and_trimmed() -> None:
    s = Settings(_env_file=None, api_keys=SecretStr(" a1 , ,b2"))
    assert s.api_key_list == ["a1", "b2"]
    assert "a1" not in repr(s)  # a secret never shows in a repr or a log
