"""The ONE outbound link door (kontrakt.json `join`, `call`): the only 2 links code writes on the page. JOIN counts the
click, then redirects to Skool; CALL books the owner's free call („Konzultace zdarma“). Both keep their referrer
(REL). Loads no other module.

door(href): "join" for JOIN or the hosted rewrite the web host serves (SEC-7), "call" for CALL, None for any other link.
"""
import json, re
from pathlib import Path

_K = json.loads((Path(__file__).parent / "kontrakt.json").read_text(encoding="utf-8"))
JOIN = _K["join"]
CALL = _K["call"]
JOIN_HOSTED = re.compile(_K["join_hosted_pattern"])
JOIN_REL = _K["links"]["join_rel"]


def door(href):
    if href == JOIN or JOIN_HOSTED.fullmatch(href or "") is not None:
        return "join"
    return "call" if href == CALL else None


def is_join(href):
    return door(href) == "join"
