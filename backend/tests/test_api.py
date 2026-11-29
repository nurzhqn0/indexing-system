"""Needs the database from docker compose with the registry imported and embedded."""
import pytest

pytestmark = pytest.mark.db
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

CASES = [("Scientific Journal of Astana IT University", "Astana IT"),
         ("Eurasian Journal of Mathematical and Computer Applications", "Eurasian Journal of Mathematical"),
         ("Journal of Problems in Computer Science and Information Technologies", "Problems in Computer")]


@pytest.mark.parametrize("q,expect", CASES)
def test_known_journal_in_top5(q, expect):
    r = client.get("/api/search", params={"q": q, "method": "hybrid"}).json()["results"][:5]
    assert any(expect.lower() in x["title"].lower() for x in r)


def test_empty_query_rejected():
    assert client.get("/api/search", params={"q": ""}).status_code == 422
