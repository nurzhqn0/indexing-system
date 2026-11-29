import json

import httpx

from app.harvest.client import PoliteClient
from app.harvest.oai import harvest
from pathlib import Path

FIX = Path(__file__).parent / "fixtures"


def make_client(tmp_path, handler):
    now = [0.0]
    sleeps = []

    def sleep(s):
        sleeps.append(s)
        now[0] += s
    http = httpx.Client(transport=httpx.MockTransport(handler))
    return PoliteClient(log_path=tmp_path / "log.jsonl", client=http, sleep=sleep, clock=lambda: now[0]), sleeps


def test_pacing_logging_and_retry(tmp_path):
    calls = []

    def handler(req):
        calls.append(req.url)
        return httpx.Response(500 if len(calls) == 1 else 200, content=b"<x/>")
    c, sleeps = make_client(tmp_path, handler)
    assert c.get_bytes("https://example.org/a") == b"<x/>"
    assert len(calls) == 2 and sleeps and min(sleeps) >= 3.0 - 1e-9
    lines = [json.loads(x) for x in (tmp_path / "log.jsonl").read_text().splitlines()]
    ok = [x for x in lines if "status" in x]
    assert [x["status"] for x in ok] == [500, 200] and len(ok[1]["sha256"]) == 64
    assert any("error" in x for x in lines)


def test_harvest_follows_token_until_empty(tmp_path):
    page1 = (FIX / "oai_aitu_page1.xml").read_bytes()
    last = b'<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><ListRecords><resumptionToken completeListSize="322" cursor="100"/></ListRecords></OAI-PMH>'
    seen = []

    def handler(req):
        seen.append(str(req.url))
        return httpx.Response(200, content=page1 if "resumptionToken" not in str(req.url) else last)
    c, _ = make_client(tmp_path, handler)
    paths = harvest("aitu", c, tmp_path / "raw")
    assert [p.name for p in paths] == ["page_001.xml", "page_002.xml"]
    assert "metadataPrefix=oai_dc" in seen[0] and "resumptionToken=cb50d61c" in seen[1]


def test_failed_harvest_keeps_previous_pages(tmp_path):
    raw = tmp_path / "raw"
    (raw / "aitu").mkdir(parents=True)
    (raw / "aitu" / "page_001.xml").write_bytes(b"OLD")
    page1 = (FIX / "oai_aitu_page1.xml").read_bytes()
    n = []

    def handler(req):
        n.append(1)
        return httpx.Response(200 if len(n) == 1 else 500, content=page1)
    c, _ = make_client(tmp_path, handler)
    try:
        harvest("aitu", c, raw)
        raised = False
    except httpx.HTTPStatusError:
        raised = True
    assert raised
    assert (raw / "aitu" / "page_001.xml").read_bytes() == b"OLD"
    assert not (raw / ".aitu.tmp").exists()
