"""OAI-PMH ListRecords harvest with resumptionToken. `python -m app.harvest.oai [--offline] [key...]`"""
import shutil
import sys
from pathlib import Path
from urllib.parse import urlencode

from app.harvest.client import ROOT, PoliteClient
from app.harvest.parse import resumption_info
from app.harvest.sources import SOURCES

RAW_DIR = ROOT / "data" / "raw"
MAX_PAGES = 200


def saved_pages(source_key: str, raw_dir: Path = RAW_DIR) -> list:
    return sorted((Path(raw_dir) / source_key).glob("page_*.xml"))


def harvest(source_key: str, client=None, raw_dir: Path = RAW_DIR) -> list:
    """Follow resumptionToken until empty; save each page to <raw_dir>/<key>/page_NNN.xml.
    Pages go to a temp dir that replaces the old one only after the whole harvest succeeded."""
    base = SOURCES[source_key].oai_base
    client = client or PoliteClient()
    final = Path(raw_dir) / source_key
    tmp = Path(raw_dir) / f".{source_key}.tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    names, token = [], None
    try:
        for n in range(1, MAX_PAGES + 1):
            params = {"verb": "ListRecords", "resumptionToken": token} if token else \
                     {"verb": "ListRecords", "metadataPrefix": "oai_dc"}
            body = client.get_bytes(f"{base}?{urlencode(params)}")
            name = f"page_{n:03d}.xml"
            (tmp / name).write_bytes(body)
            names.append(name)
            token, _ = resumption_info(body)
            if not token:
                break
        else:
            raise RuntimeError(f"{source_key}: more than {MAX_PAGES} pages")
        old = Path(raw_dir) / f".{source_key}.old"
        shutil.rmtree(old, ignore_errors=True)
        if final.exists():
            final.rename(old)
        tmp.rename(final)
        shutil.rmtree(old, ignore_errors=True)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return [final / n for n in names]


if __name__ == "__main__":
    args = sys.argv[1:]
    offline = "--offline" in args
    keys = [a for a in args if a != "--offline"] or list(SOURCES)
    for k in keys:
        print(k, [p.name for p in (saved_pages(k) if offline else harvest(k))])
