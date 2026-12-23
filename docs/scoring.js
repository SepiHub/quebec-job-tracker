// Compares one job's facts with a profile: match %, odds and the reasons.
// Match % is a weighted share. Odds is a rule of thumb in four steps, not a
// probability: it starts from the match and drops for gaps that usually get an
// application rejected.
import {fit} from "./background.js";

const RELATED_CREDIT = 0.5;
const STEPS = ["Long shot", "Low", "Fair", "Good"];
export const EDUCATION = {1: "High school", 2: "College (DEC/AEC)", 3: "Bachelor's", 4: "Master's", 5: "Doctorate"};

export function score(job, profile, {related = {}, licences = []} = {}) {
  const known = new Set(profile.skills), have = [], partial = [], missing = [], reasons = [], parts = [];
  let got = 0, total = 0, drops = 0;
  for (const [name, weight] of Object.entries(job.skills).sort((a, b) => b[1] - a[1])) {
    total += weight;
    if (known.has(name)) { have.push(name); got += weight; }
    else if ((related[name] || []).some(other => known.has(other))) { partial.push(name); got += weight * RELATED_CREDIT; }
    else missing.push(name);
  }
  // With one or two skills listed the share says little, so pull it towards 50%.
  if (total) parts.push([75, (got + 0.5) / (total + 1)]);
  for (const name of licences) if (missing.includes(name)) { reasons.push("Needs: " + name); drops += 2; }
  const fits = fit(job.field, profile.background);
  if (fits != null) parts.push([25, fits]);
  if (fits === 0) reasons.push("Outside your past jobs and studies");
  if (job.years != null) {
    const gap = job.years - profile.years;
    parts.push([15, gap <= 0 ? 1 : Math.max(0, 1 - gap / 5)]);
    if (gap > 0) { reasons.push(`Asks for ${job.years}+ years, you have ${profile.years}`); drops += gap <= 2 ? 1 : 2; }
  }
  if (job.education && profile.education) {
    const gap = job.education - profile.education;
    parts.push([10, gap <= 0 ? 1 : gap === 1 ? 0.4 : 0]);
    if (gap > 0) { reasons.push("Asks for " + EDUCATION[job.education]); drops += 1; }
  }
  for (const name of ["french", "english"]) {
    const level = profile[name];
    if (!job[name] || !level) continue;
    parts.push([5, {fluent: 1, working: 0.6, none: 0}[level]]);
    if (level !== "fluent") { reasons.push(name[0].toUpperCase() + name.slice(1) + " needed"); drops += level === "none" ? 2 : 1; }
  }
  const weight = parts.reduce((sum, part) => sum + part[0], 0);
  // Without any listed skills there is nothing to compare, so no match is shown.
  const match = total ? Math.round(100 * parts.reduce((sum, [w, value]) => sum + w * value, 0) / weight) : null;
  if (job.senior && profile.years < 8 && !(job.years != null && job.years <= profile.years)) { reasons.push("Senior-level title"); drops += 1; }
  if (job.intern) { reasons.push("Internship: usually for current students"); drops += 2; }
  if (job.certs.length) { reasons.push("Mentions " + job.certs.join(", ")); if (!job.certs_optional) drops += 1; }
  if (job.work === "Remote") { reasons.push("Remote jobs get more applicants"); drops += 1; }
  const base = match >= 70 ? 3 : match >= 50 ? 2 : match >= 35 ? 1 : 0;
  const odds = match == null || Object.keys(job.skills).length < 2 ? "Not enough info" : STEPS[Math.max(0, base - drops)];
  return {match, odds, have, partial, missing, reasons};
}
