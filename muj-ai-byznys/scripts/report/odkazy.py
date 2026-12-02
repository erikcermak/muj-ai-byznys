"""The ONE community link (kontrakt.json `join`): counts the click, then redirects to Skool. Loads no other module.

is_join(href): JOIN itself, or the hosted rewrite the web host serves (SEC-7).
"""
import json, re
from pathlib import Path

_K = json.loads((Path(__file__).parent / "kontrakt.json").read_text(encoding="utf-8"))
JOIN = _K["join"]
JOIN_HOSTED = re.compile(_K["join_hosted_pattern"])
JOIN_REL = _K["links"]["join_rel"]


def is_join(href):
    return href == JOIN or JOIN_HOSTED.fullmatch(href or "") is not None
