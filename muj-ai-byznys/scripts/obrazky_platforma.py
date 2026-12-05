"""A real platform as the place a picture shows (owner 2026-12-04): Airbnb, Sreality, Facebook… drawn as its real UI.

over(name, look) -> (label or None, Czech errors): the one check of a brief asset's or way record's `platforma`: a known
platform (obrazky_druh.ZNACKY gives its spelling), never a device maker, only on a look that draws an app frame.
do_promptu(prompt, name) -> the prompt with the brand ban swapped for the platform rule (obrazky-sceny.json `platform`).
Do not: let a platform name into the words drawn on the picture or the ad copy; its UI comes from the rule alone,
and the rule keeps it the place, never the seller, partner or endorser (obrazky_druh.tvrzeni guards the texts).
"""
from obrazky_druh import ZNACKY, znama
from obrazky_nabidka import LOOKS, SCENES

_RULE, _LOOK = SCENES["platform"]["rule"], SCENES["platform"]["look"]


def bere(look):
    """True when the look draws a platform's own app frame (it carries a phrase the platform rule swaps)."""
    en = (LOOKS["looks"].get(look) or {}).get("en") or ""
    return any(old in en for old, _ in _LOOK)


def over(name, look):
    if name is None or isinstance(name, str) and (not name.strip() or name.strip().startswith("✍")):
        return None, []
    label = znama(name) if isinstance(name, str) else None
    if not label:
        return None, ["platforma „%s“ neznám, napiš jednu z: %s, nebo nech prázdné" % (name, ", ".join(ZNACKY))]
    if not bere(look):
        return None, ["platforma %s patří jen ke vzhledu, který kreslí aplikaci nebo web (vzor prázdný = volná obrazovka), "
                      "„%s“ ji neukáže" % (label, look)]
    return label, []


def do_promptu(prompt, name):
    label = znama(name) if isinstance(name, str) else None
    if not label:
        return prompt
    old, new = _RULE
    assert old in prompt, old  # a reworded scene rule must not leave the brand ban beside the platform's logo
    prompt = prompt.replace(old, new.format(platform=label))
    for old, new in _LOOK:
        prompt = prompt.replace(old, new.format(platform=label))
    return prompt
