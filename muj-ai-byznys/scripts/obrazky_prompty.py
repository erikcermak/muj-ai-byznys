"""Image prompts for the paid adapter, one per brief asset; network-free, so the free SVG gallery reuses the shot list.

shots(b) -> [{file, slug, kind, viewer, caption, ratio, platform_copy, prompt, follow?, inspiration?, logo?}] in brief order.
Colours: obrazky_nabidka.style_of (brand, plan `barva`, style); a style with a report colour is swapped for barvy.paleta_pro.
An asset with `plocha` (a way screenshot) gets the one-text-per-element rule; a look with `reviews` swaps the review ban for
the scoped star rule (LOOKS review_rules), the only place a prompt may ask for stars; a `zivot` look (a real-life scene)
swaps the faces rule for invented people; an asset's `platforma` swaps the brand ban for that platform's UI (obrazky_platforma).
"""
from obrazky_obrazovka import split_areas, surface, visual_look
from kresleni.barvy import ok_style, paleta_pro
from obrazky_nabidka import LOOKS, SCENES, _lum, style_of
import obrazky_gif as gif
import obrazky_logo as logo
from obrazky_platforma import do_promptu


def _line(area, fill):
    t = area["text"]
    words = " and ".join('"%s"' % x for x in t) if isinstance(t, list) else '"%s"' % t
    who = area.get("speaker")
    role = area["role"] + (", " + SCENES["speakers"][who].format(fill=fill, text=on_accent(fill)) if who else "")
    return role + ": " + words


def on_accent(hexc):
    """White on any accent that carries it (2:1, big bold text); near-black only on very light ones like yellow."""
    return "#FFFFFF" if 1.05 / (_lum(hexc) + 0.05) >= 2 else "#111111"


def _reviews(prompt, look):
    look = look or {}
    for old, new in (LOOKS["review_rules"] if look.get("reviews") else []) + (LOOKS["people_rules"] if look.get("zivot") else []):
        assert old in prompt, old  # a reworded scene rule must not quietly keep the review ban
        prompt = prompt.replace(old, new)
    return prompt


def shots(b):
    """One generator request per asset, in brief order; `follow` = file stem of its reference frame."""
    lang = b["language"]
    frames = {a["slug"]: (a["ratio"], a.get("scene")) for a in b["assets"]}
    follows, out = gif.follows(b.get("gifs"), frames), []
    for i, a in enumerate(b["assets"], 1):
        st = style_of(b, a.get("viewer", "kupujici"))
        c = st["colors"]
        if not b.get("brand") and not b.get("barva") and not ok_style(b["style"]):
            c = paleta_pro(None, c["accent"], b["offer"].get("name") or "")
        about = dict(c, type=st["type"], shape=st["shape"], icons=st["icons"], components=st["components"], feel=st["feel"],
                     industry=b["industry"], audience=b["audience"], colors=", ".join(c[k] for k in ("ink", "canvas", "accent")), mood=st["feel"])
        (over, screen), look = split_areas(b, a), LOOKS["looks"].get(a.get("look"))
        rule = (SCENES["text_rule"].format(language=SCENES["language"][lang]) if over or screen
                else SCENES["no_text_rule"])
        if look:  # the look sets composition, camera and light; the scene only says what is in it
            shows = (LOOKS["looks"].get(visual_look(b, a)) or {}).get("visual") if screen else None  # a video or print is itself
            en = look["en"].replace("{visual}", shows or look.get("visual_device" if screen else "visual_photo", ""))
            parts = [en.format(**c, on_accent=on_accent(c["accent"]), on_ink=on_accent(c["ink"]), scarcity=LOOKS["scarcity"] if b["offer"].get("scarcity") else "")] + ([LOOKS["this"] + " " + a["scene"]] if a.get("scene") else [])
            base = next((k for k in ("zivot", "photo", "plain", "flat", "plocha") if look.get(k)), None)
            parts.append(LOOKS["base_" + base if base else "base"].format(**about))
            rule += (" " + LOOKS["fine_text"]) if look.get("fine") and over else ""
        else:
            parts = [a.get("scene") or SCENES["package"]["scene"], SCENES["style"].format(**about),
                     LOOKS["system"].format(**about)]
        on = surface(a, b) if over or screen else None  # the one place screen and page wording joins a prompt
        rule = SCENES["screen_rule"][on] + " " + rule if on else rule
        rule += " " + LOOKS["plocha_text"] if a.get("plocha") and (over or screen) and not (look or {}).get("zivot") else ""
        if over:
            parts += [(look or {}).get("layout") or SCENES["layout"]] + [_line(r, c["ink"]) for r in over]
        if screen:
            parts += [SCENES["screen_layout_on"].get(on, SCENES["screen_layout"])] + [_line(r, c["ink"]) for r in screen]
        parts.append(SCENES["colour_rule"])
        parts.append(SCENES["rules"].format(text_rule=rule if look else SCENES["device_rule"] + " " + rule))
        s = {"file": "%02d-%s" % (i, a["slug"]), "slug": a["slug"], "kind": a["kind"],
             "viewer": a.get("viewer", "kupujici"), "caption": a["caption"], "ratio": a["ratio"],
             "platform_copy": a.get("platform_copy"),
             "prompt": do_promptu(_reviews(" ".join(parts), look), a.get("platforma"))}
        if a.get("inspiration"):
            s["inspiration"] = a["inspiration"]
            s["insp_prompt"] = LOOKS["inspiration_rule"] + " " + s["prompt"]
        out.append(s)
    for a, s in zip(b["assets"], out):
        logo.plan(b, a, s)
    stem = {s["slug"]: s["file"] for s in out}
    for s in out:
        if s["slug"] in follows:
            s["follow"] = stem[follows[s["slug"]]]
            s["follow_prompt"] = SCENES["follow_rule"] + " " + s["prompt"]
    return out
