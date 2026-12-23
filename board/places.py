"""Distances from Lévis, using places.json.

places.json comes from the Canadian Geographical Names Service (Natural Resources
Canada, Open Government Licence - Canada): {simplified town name: [lat, lon]}.
"""
import json
import math
import re
import unicodedata
from pathlib import Path

# Names shared by several places, where the job ads clearly mean this one.
MEANT = {"saintlaurent": [45.5, -73.67], "sainthubert": [45.49, -73.42], "saintleonard": [45.59, -73.6],
         "wendake": [46.86, -71.35], "saintnicolas": [46.7, -71.39]}


def simplify(name):
    name = unicodedata.normalize("NFD", (name or "").lower().replace("œ", "oe"))
    name = re.sub(r"^ville de ", "", name)
    return re.sub(r"[^a-z0-9]", "", name)


PLACES = json.loads(Path(__file__).with_name("places.json").read_text("utf-8"))
PLACES.update(MEANT)
LEVIS = PLACES["levis"]


def km_from_levis(town):
    """Straight-line distance in km, or None for an unknown town."""
    spot = PLACES.get(simplify(town))
    if not spot:
        return None
    lat1, lon1, lat2, lon2 = map(math.radians, (*LEVIS, *spot))
    part = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return round(2 * 6371 * math.asin(math.sqrt(part)))
