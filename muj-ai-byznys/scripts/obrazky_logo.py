"""The seller's real logo from `brand.logo`, only on the web mockups: the model gets the file as its
reference image and shows it in the nav. Ads and posts stay without a logo (owner ruling 2026-11-29).
"""
from obrazky_nabidka import LOOKS

WEB_LOOKS = ("web-notebook", "web-mobil")


def plan(b, a, s):
    """Adds the logo reference to a web mockup shot."""
    logo = (b.get("brand") or {}).get("logo")
    if logo and a.get("look") in WEB_LOOKS and not a.get("inspiration"):
        s["inspiration"] = logo
        s["insp_prompt"] = LOOKS["logo_rule"] + " " + s["prompt"].replace(", emoji or logos", " or emoji")  # base bans logos
