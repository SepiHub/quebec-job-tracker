// The visitor's own town. It is chosen here and kept only in this browser.
let list = null;

export const simplify = name => name.toLowerCase().replaceAll("œ", "oe").normalize("NFD").replace(/[^a-z0-9]/g, "");

// The list is only fetched when someone is about to use it.
export async function loadPlaces() {
  if (!list) {
    const response = await fetch("data/places.json");
    if (!response.ok) throw Error(response.status);
    list = (await response.json()).map(([name, lat, lon]) => ({name, at:[lat, lon], key:simplify(name)}));
  }
  return list;
}

export const findTown = (places, text) => { const key = simplify(text); return key ? places.find(p => p.key === key) : undefined; };

export function suggestTowns(places, text, most = 8) {
  const key = simplify(text);
  if (!key) return [];
  const starts = places.filter(p => p.key.startsWith(key)), inside = places.filter(p => !p.key.startsWith(key) && p.key.includes(key));
  return [...starts, ...inside].slice(0, most);
}

// A CV's address, such as "Gatineau, Québec" or "Alma (QC)". Schools and employers
// don't match, because the whole name has to be a town.
export function townInCv(places, text) {
  for (const [, name] of text.matchAll(/(\p{Lu}[\p{L}'’.\- ]{2,40}?)(?:\s*[,(]\s*(?:Qu[eé]bec|QC)|\s+QC)(?!\p{L})/giu)) {
    const town = findTown(places, name);
    if (town) return town;
  }
}

// Straight-line distance in km.
export function distance([lat1, lon1], [lat2, lon2]) {
  const rad = Math.PI / 180, part = Math.sin((lat2 - lat1) * rad / 2) ** 2 + Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin((lon2 - lon1) * rad / 2) ** 2;
  return Math.round(12742 * Math.asin(Math.sqrt(part)));
}
