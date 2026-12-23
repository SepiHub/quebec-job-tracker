"""Where Quebec's towns are, from docs/data/places.json.

The list comes from the Canadian Geographical Names Service (Natural Resources
Canada, Open Government Licence - Canada), one row per name: [name, latitude,
longitude], cities first. Names shared by distant places are left out, except where
job ads clearly mean one of them. The website uses the same file.
"""
import json
import re
import unicodedata
from pathlib import Path

FILE = Path(__file__).parent.parent / "docs" / "data" / "places.json"


def simplify(name):
    name = unicodedata.normalize("NFD", (name or "").lower().replace("œ", "oe"))
    name = re.sub(r"^ville de ", "", name)
    return re.sub(r"[^a-z0-9]", "", name)


PLACES = {simplify(name): (name, lat, lon) for name, lat, lon in json.loads(FILE.read_text("utf-8"))}


def locate(town):
    """[latitude, longitude], or None for an unknown town."""
    found = PLACES.get(simplify(town))
    return list(found[1:]) if found else None
