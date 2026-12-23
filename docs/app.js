import {FIELD_NAMES, fit} from "./background.js";
import {score, EDUCATION} from "./scoring.js";
import {readFile, checkText, suggest} from "./cv.js";
import {loadPlaces, findTown, suggestTowns, townInCv, distance, simplify} from "./places.js";

const $ = id => document.getElementById(id), RANK = {"Good":3,"Fair":2,"Low":1,"Long shot":0,"Not enough info":-1};
const FILTERS = ["q","days","area","work","odds","match","mine","sort"], GOOD = 60;
const SAMPLE = `Sample Person
Work experience
Data analyst, Example Inc., 2021 - 2025
SQL Server, Power BI, Excel and Python reports. Automation of business processes, documentation and user support for five departments of the company.
Education
College diploma (DEC) in computer science
Languages: French (fluent), English (fluent)`;
// What to look for on other sites, in French because most local ads are.
const SEARCHES = {
  "Programming": ["programmeur", "programmeur"], "Data and databases": ["analyste de données", "analyste-de-donnees"],
  "Business and systems analysis": ["analyste d'affaires", "analyste-programmeur"], "IT support and networks": ["technicien informatique", "technicien-en-informatique"],
  "Architecture and cloud": ["architecte TI", "architecte"], "Cybersecurity": ["cybersécurité", ""], "Accounting and finance": ["comptable", "comptable"],
  "Office and administration": ["adjoint administratif", "adjoint-administratif"], "Health care": ["préposé aux bénéficiaires", "prepose-aux-beneficiaires"],
  "Education and childcare": ["enseignant", "enseignant"], "Social services": ["intervenant", "intervenant"],
  "Engineering and automation": ["automatisation", "technicien-en-automatisation"],
};
// Jobillico has no page for many smaller towns, so those get its Quebec-wide search.
const JOBILLICO_TOWNS = "montreal quebec laval gatineau longueuil sherbrooke saguenay levis troisrivieres terrebonne saintjeansurrichelieu repentigny brossard drummondville saintjerome granby blainville sainthyacinthe shawinigan rimouski victoriaville boucherville rouynnoranda soreltracy saintgeorges septiles alma thetfordmines magog joliette baiecomeau riviereduloup vaudreuildorion mirabel beloeil montmagny".split(" ");
const slugOf = name => name.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").replace(/[^a-z0-9]+/g, "-");
const FIELDS_SHOWN = 6;
let allFields = false;
let data = {jobs:[], rules:{skills:{}, related:{}, education:[]}}, shown = 40, field = "", saving = true;
let profile = load("profile", null), log = load("log", {}), town = load("town", null);

// Everything personal is kept in this browser only.
function load(name, fallback) { try { return JSON.parse(localStorage.getItem("jobs." + name)) ?? fallback; } catch { return fallback; } }
function store(name, value) { try { localStorage.setItem("jobs." + name, JSON.stringify(value)); saving = true; } catch { saving = false; } return saving; }
const ready = () => !!profile;
const today = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10); };

// Page elements are built with textContent, so text from job ads can't run as code.
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids.filter(k => k != null && k !== "" && k !== false)); return e; };
const fill = match => { const bar = el("i"); bar.style.width = (match || 0) + "%"; return bar; };
const daysAgo = d => Math.round((Date.parse(today()) - Date.parse(d)) / 864e5);
const ago = d => { const n = daysAgo(d); return n <= 0 ? "Today" : n === 1 ? "Yesterday" : n + " days ago"; };
const nice = t => t ? t[0].toUpperCase() + t.slice(1) : "";
const money = n => "$" + Math.round(n).toLocaleString("en-CA");
const range = (low, high, show) => high > low ? `${show(low)} to ${show(high)}` : show(high);
const hourly = n => "$" + (Number.isInteger(n) ? n : n.toFixed(2));
// The yearly figure, then how it was worked out and how it compares.
function pay(j) {
  if (!j.pay_low) return ["Pay not listed"];
  const year = range(j.pay_low, j.pay_high, money) + " a year";
  if (j.pay_guess) return ["Estimated " + year, "no pay in the ad, so this is the usual range for this kind of job"];
  return [(j.rate ? "About " : "") + year, j.rate && range(...j.rate, hourly) + " an hour" + (j.hours ? `, ${range(...j.hours, String)} hours a week` : ""), versus(j)].filter(Boolean);
}
function versus(j) {
  if (j.versus == null) return "";
  return Math.abs(j.versus) < 5 ? "usual pay for this kind of job" : `${Math.abs(j.versus)}% ${j.versus > 0 ? "more" : "less"} than usual`;
}
const payLine = j => { const [main, ...rest] = pay(j); return el("div", {className:"pay"}, el("strong", {textContent:main}), rest.length ? " · " + rest.join(" · ") : ""); };
const say = t => $("status").textContent = t;

function logJob(j) {
  const {status, notes, match, odds, have, partial, missing, reasons, closed, ...facts} = j;
  // Keep a copy of the job, so it stays on your list after the ad closes.
  if (status || notes) log[j.id] = {status, notes, job:facts}; else delete log[j.id];
  say(store("log", log) ? "Saved in this browser" : "Not saved: this browser is blocking storage");
}

function rescore() {
  const listed = new Set(data.jobs.map(j => j.id)), now = today();
  const old = Object.values(log).filter(entry => !listed.has(entry.job.id)).map(entry => ({...entry.job, closed:true}));
  view = [...data.jobs, ...old].map(j => ({...j, km:town && j.at ? distance(town.at, j.at) : null, closed:j.closed || (j.expires || "9999") < now, status:log[j.id]?.status || "", notes:log[j.id]?.notes || "",
    ...(ready() ? score(j, profile, data.rules) : {match:null, odds:"Not enough info", have:[], partial:[], missing:[], reasons:[]})}))
    .filter(j => !j.closed || j.status || j.notes);
}
let view = [];

function card(j) {
  const odds = el("span", {className:"odds o-" + j.odds.split(" ")[0], textContent:"Odds: " + j.odds.toLowerCase()});
  const chips = (list, cls, tip) => list.map(s => el("span", {className:"chip " + cls, textContent:s, title:tip}));
  const facts = [j.employer, j.place !== j.city ? `${j.place} (listed in ${j.city})` : j.city, j.km != null && (j.km || "under 1") + " km", j.work, ago(j.posted)].filter(Boolean).join(" · ");
  const asks = [j.years != null && (j.years ? j.years + "+ years" : "No experience needed"), EDUCATION[j.education], j.french && "French", j.english && "English"].filter(Boolean).join(", ");
  const notes = el("textarea", {value:j.notes, placeholder:"Notes: who you talked to, follow-up date…"}); notes.setAttribute("aria-label", "Notes");
  const status = el("select", {}, ...[["","Not logged"],["saved","Saved"],["applied","Applied"],["interview","Interview"],["offer","Offer"],["rejected","Rejected"],["hidden","Hide"]].map(([v,t]) => el("option", {value:v, textContent:t}))); status.value = j.status; status.setAttribute("aria-label", "Status");
  const save = () => { Object.assign(j, {status:status.value, notes:notes.value}); logJob(j); };
  status.onchange = () => { save(); draw(); }; notes.onchange = save;
  return el("article", {className:"job" + (ready() ? "" : " plain")},
    ready() && el("div", {className:"match"}, el("b", {textContent:j.match == null ? "–" : j.match + "%"}), el("span", {className:"soft small", textContent:"match"}), el("div", {className:"bar"}, fill(j.match))),
    el("div", {},
      el("h2", {textContent:nice(j.source_title || j.title)}),
      el("div", {className:"soft facts", textContent:facts}),
      payLine(j),
      el("div", {className:"small", textContent:"Field: " + j.field}),
      asks && el("div", {className:"small", textContent:"Asks for: " + asks}),
      el("div", {className:"chips"}, ...!ready() ? chips(Object.keys(j.skills), "", "Mentioned in the ad") : [], ...chips(j.have, "have", "You have this"), ...chips(j.partial, "part", "You know something close"), ...chips(j.missing, "miss", "Not in your profile")),
      !j.described && el("div", {className:"small soft", textContent:"Job Bank has no description for this one. Open the ad to read it."}),
      j.reasons.length && el("div", {className:"small reasons", textContent:j.reasons.join(" · ")}) || null,
      el("details", {}, el("summary", {textContent:"Notes"}), el("p", {className:"small soft", textContent:[j.source && "Found on " + j.source, j.expires && "closes " + j.expires, j.copies > 1 && `listed ${j.copies} times`].filter(Boolean).join(", ")}), notes)),
    el("div", {className:"side"}, ready() && odds, el("a", {href:/^https:/.test(j.url) ? j.url : "#", target:"_blank", rel:"noopener noreferrer", textContent:j.closed ? "Closed" : "View and apply"}), status));
}

const top3 = (jobs, key) => { const n = {}; jobs.forEach(j => j[key].forEach(s => n[s] = (n[s] || 0) + 1)); return Object.entries(n).sort((a,b) => b[1] - a[1]).slice(0,3).map(x => x[0]).join(", "); };
function drawFields(jobs) {
  const groups = {};
  for (const j of jobs) (groups[j.field] ??= []).push(j);
  // Ads that name fewer than two skills can't be judged, so they don't count as matches.
  const rows = Object.entries(groups).map(([name, all]) => {
    const judged = all.filter(j => j.odds !== "Not enough info"), good = judged.filter(j => j.match >= GOOD);
    return {name, all, good, judged:judged.length, average: judged.length ? Math.round(judged.reduce((t,j) => t + j.match, 0) / judged.length) : 0};
  }).sort((a,b) => !ready() ? b.all.length - a.all.length : b.good.length - a.good.length || b.average - a.average);
  // Keep the page short: the best fields first, plus the one that is selected.
  const hiddenFields = Math.max(0, rows.length - FIELDS_SHOWN);
  $("moreFields").hidden = !hiddenFields;
  $("moreFields").textContent = allFields ? "Show fewer fields" : `Show ${hiddenFields} more field${hiddenFields === 1 ? "" : "s"}`;
  if (!allFields) rows.splice(0, rows.length, ...rows.filter((r, i) => i < FIELDS_SHOWN || r.name === field));
  drawElsewhere(field || rows[0]?.name);
  if (field && !groups[field]) rows.push({name:field, all:[], good:[], judged:0, average:0});
  $("fields").replaceChildren(...rows.map(r => {
    const have = top3(r.all, "have"), miss = top3(r.all, "missing");
    const b = el("button", {className:"field" + (ready() && r === rows[0] ? " best" : ""), type:"button", onclick:() => { field = field === r.name ? "" : r.name; shown = 40; draw(); document.querySelector("[data-field='" + r.name + "']")?.focus({preventScroll:true}); }},
      el("strong", {textContent:r.name}),
      el("span", {className:"n", textContent:ready() ? `${r.good.length} of ${r.all.length} jobs match well` : r.all.length + (r.all.length === 1 ? " job" : " jobs")}),
      ready() && el("div", {className:"soft small", textContent:r.judged ? `Average match ${r.average}%` : "Not enough info to judge"}),
      have && el("div", {className:"small", textContent:"You have: " + have}),
      miss && el("div", {className:"soft small", textContent:(ready() ? "Often asked, not in your profile: " : "Often asked: ") + miss}));
    b.dataset.field = r.name; b.setAttribute("aria-pressed", field === r.name);
    return b;
  }));
}

// Recent jobs with something going for them: a good match, better pay than usual
// for that kind of job, or work from home. Only shown with a CV, for fields that suit it.
const NEW_DAYS = 7, PICKS = 4, POOR_PAY = -15;
function perks(j) {
  const found = [];
  if (j.match >= GOOD) found.push([`${j.match}% match`, 1 + j.match / 50]);
  if (j.versus >= 10) found.push([`Pays ${j.versus}% more than usual`, j.versus / 25]);
  if (j.work !== "On site" && j.work !== "Not stated") found.push([j.work === "Remote" ? "Fully remote" : j.work, 0.7]);
  return found;
}
function drawPicks(jobs) {
  $("picksBox").hidden = !ready();
  if (!ready()) return;
  const seen = new Set();
  const suits = j => !["Long shot", "Not enough info"].includes(j.odds) && (j.match >= GOOD || (j.match >= 40 && fit(j.field, profile.background) !== 0));
  const list = jobs.filter(j => !j.status && !j.closed && daysAgo(j.posted) <= NEW_DAYS && !(j.versus <= POOR_PAY) && suits(j))
    .map(j => ({j, found:perks(j)})).filter(p => p.found.length)
    .map(p => ({...p, points:p.found.reduce((sum, [, points]) => sum + points, 0) + p.j.match / 50 - daysAgo(p.j.posted) / 14}))
    .sort((a,b) => b.points - a.points)
    .filter(({j}) => { const key = (j.title + j.employer).toLowerCase(); return !seen.has(key) && seen.add(key); }).slice(0, PICKS);
  $("picksNote").textContent = !list.length ? `Nothing from the last ${NEW_DAYS} days stands out with these filters.`
    : `From the last ${NEW_DAYS} days, using the filters above: good matches, better pay or work from home, in fields that suit your CV.`;
  const wider = el("button", {textContent:list.length ? "See more from all of Quebec" : "Look in all of Quebec", onclick:() => { $("area").value = "all"; draw(); }});
  $("picks").replaceChildren(...list.map(({j, found}) => el("article", {className:"pick-job"},
    el("h3", {}, el("a", {href:/^https:/.test(j.url) ? j.url : "#", target:"_blank", rel:"noopener noreferrer", textContent:nice(j.title)})),
    el("div", {className:"soft", textContent:[j.employer, j.place, j.km != null && (j.km || "under 1") + " km", ago(j.posted)].filter(Boolean).join(" · ")}),
    payLine(j.versus >= 10 ? {...j, versus:null} : j), el("div", {className:"chips"}, ...found.map(([text]) => el("span", {className:"chip have", textContent:text})))) ),
    ...list.length < PICKS && town && $("area").value !== "all" ? [wider] : []);
}

function drawElsewhere(name) {
  const [words, slug] = SEARCHES[name] || ["", ""], typed = $("q").value.trim(), q = typed || words, near = town ? +$("area").value || 0 : 0;
  const link = (base, values) => base + "?" + new URLSearchParams(values);
  const sites = [
    ["Indeed", link("https://emplois.ca.indeed.com/jobs", {q, l:near ? town.name + ", QC" : "Québec", ...(near && {radius:Math.min(near, 100)}), sort:"date"})],
    ["Québec emploi", link("https://www.quebecemploi.gouv.qc.ca/", {q})],
    // Jobillico only has pages for job names it knows, so it can't take typed words.
    !typed && slug && ["Jobillico", `https://www.jobillico.com/recherche-emploi/${slug}${near && JOBILLICO_TOWNS.includes(simplify(town.name)) ? `/${slugOf(town.name)}/quebec` : ""}`],
    ["Desjardins", link("https://desjardins-workplace.relevance.studio/", {SearchSensor:JSON.stringify(q)})],
  ].filter(Boolean);
  $("elsewhereNote").textContent = q ? `These open a search for “${q}”. Jobs there aren't on this page. Click a field or type in Search to change it.` : "Click a field or type in Search first.";
  $("elsewhere").replaceChildren(...sites.map(([text, href]) => el("a", {className:"site", href, target:"_blank", rel:"noopener noreferrer", textContent:text})));
}

function draw() {
  const f = Object.fromEntries(FILTERS.map(id => [id, $(id).value]));
  $("matchLabel").textContent = "Match: " + (+f.match ? f.match + "% or more" : "any");
  store("filters2", f);
  // Without a town there is nothing to measure from, so all of Quebec is shown.
  const near = town && f.area !== "all" ? +f.area : 0;
  $("area").disabled = !town; $("areaLabel").textContent = town ? "Distance" : "Distance (add town)";
  $("fieldsTitle").textContent = ready() ? "Your best fields" : "Fields";
  $("fieldsNote").textContent = ready() ? `Ranked by how many jobs match you ${GOOD}% or more, using the filters above. Click one to see its jobs.` : "Add your CV to see which ones match you best. Click one to see its jobs.";
  const words = f.q.toLowerCase().split(/\s+/).filter(Boolean);
  let jobs = view.filter(j => {
    const text = [j.title, j.source_title, j.employer, j.city, j.place, ...Object.keys(j.skills)].join(" ").toLowerCase();
    return words.every(w => text.includes(w)) && daysAgo(j.posted) <= +f.days
      && (!near || (j.km != null && j.km <= near) || (j.work === "Remote" && f.work !== "near"))
      && (f.work === "any" || (f.work === "near" ? j.work !== "Remote" : f.work === "flex" ? j.work !== "On site" : j.work === "Remote"))
      && (f.odds === "all" || RANK[j.odds] >= +f.odds) && (!+f.match || (j.match ?? 0) >= +f.match)
      && (f.mine === "open" ? j.status !== "hidden" : f.mine === "new" ? !j.status : j.status === f.mine);
  });
  drawPicks(jobs);
  drawFields(jobs);
  if (field) jobs = jobs.filter(j => j.field === field);
  const by = {match:(a,b) => (b.match ?? -1) - (a.match ?? -1), posted:(a,b) => b.posted.localeCompare(a.posted), pay:(a,b) => (b.pay_high || 0) - (a.pay_high || 0)};
  by.odds = (a,b) => RANK[b.odds] - RANK[a.odds] || by.match(a,b);
  jobs.sort((a,b) => by[f.sort](a,b) || by.posted(a,b));
  $("count").textContent = jobs.length + (jobs.length === 1 ? " job" : " jobs") + (field ? " in " + field : "");
  $("list").replaceChildren(...jobs.slice(0, shown).map(card));
  if (!jobs.length) $("list").append(el("p", {className:"panel", textContent:view.length ? "No jobs match these filters. Try a wider area or a lower match." : "No jobs are listed right now. Come back tomorrow."}));
  if (jobs.length > shown) $("list").append(el("button", {textContent:`Show more (${jobs.length - shown} left)`, onclick:() => { shown += 40; draw(); }}));
}

function fillProfile(fresh = []) {
  const p = profile || {years:0, education:0, french:"", english:"", skills:[]}, form = $("profile");
  for (const k of ["years","education","french","english"]) form.elements[k].value = p[k];
  for (const kind of ["worked", "studied"]) $(kind).replaceChildren(...FIELD_NAMES.map(name => el("label", {}, el("input", {type:"checkbox", name:kind, value:name, checked:!!p.background?.[kind]?.includes(name)}), " " + name)));
  $("skills").replaceChildren(...Object.keys(data.rules.skills).map(s => el("label", {className:fresh.includes(s) ? "fresh" : ""}, el("input", {type:"checkbox", name:"skill", value:s, checked:p.skills.includes(s)}), " " + s)));
}
function useProfile(next) { profile = next; const kept = store("profile", profile); drawSaved(); rescore(); draw(); return kept; }
// On later visits, make it clear that the CV doesn't have to be added again.
function drawSaved() {
  const saved = ready() && saving, count = saved && profile.skills.length;
  $("cvTitle").textContent = saved ? "Your CV profile is saved" : "Match jobs with your CV";
  $("cvPick").textContent = saved ? "Use a different CV" : "Choose your CV";
  $("cvSaved").textContent = saved ? `${count} skill${count === 1 ? "" : "s"} and ${profile.years} year${profile.years === 1 ? "" : "s"} of experience. ${profile.background ? "You don't need to add your CV again in this browser." : "Add your CV once more so your past jobs and studies count too."}` : "";
  $("cvSaved").hidden = $("forget").hidden = !saved;
  $("sample").hidden = $("cvPrivacy").hidden = $("cvTypes").hidden = $("cvPaste").hidden = saved;
}
function openProfile(open) { $("profile").hidden = !open; $("showProfile").setAttribute("aria-expanded", open); }

async function readCv(getText) {
  const box = $("cvResult"); box.hidden = false; box.textContent = "Reading…";
  try {
    const text = await getText(), home = town ? null : await loadPlaces().then(places => townInCv(places, text)).catch(() => null);
    if (home) useTown(home);
    const found = suggest(text, data.rules), read = [], unread = [];
    const next = {years:found.years ?? 0, education:found.education ?? 0, french:found.french ?? "", english:found.english ?? "", skills:found.skills, background:found.background};
    const kept = useProfile(next); fillProfile(found.skills);
    for (const [k, name] of [["years","experience"],["education","education"],["french","French"],["english","English"]]) {
      if (found[k] == null) unread.push(name);
      else read.push(k === "years" ? found.years + " years of experience" : name + ": " + $("profile").elements[k].selectedOptions[0].textContent);
    }
    if (home) read.push("town: " + home.name);
    const {worked, studied} = found.background;
    if (worked.length) read.push("past work: " + worked.join(", ")); else unread.push("past job fields");
    if (studied.length) read.push("studies: " + studied.join(", ")); else unread.push("field of study");
    box.textContent = `Found ${found.skills.length} skills. ${read.length ? nice(read.join("; ")) + ". " : ""}${unread.length ? "Not found: " + unread.join(", ") + ". " : ""}Use Edit profile to fix anything it got wrong.${kept ? "" : " This browser is blocking storage, so it will be forgotten when you leave."}`;
  } catch (e) { box.textContent = e.message; }
}

for (const [k, v] of Object.entries(load("filters2", {}))) if (FILTERS.includes(k)) { $(k).value = v; if ($(k).value !== v) $(k).selectedIndex = 0; }
function useTown(next) {
  town = next ? {name:next.name, at:next.at} : null;
  store("town", town); $("town").value = town?.name || ""; $("town").setCustomValidity("");
  rescore(); draw();
}
$("town").value = town?.name || "";
$("town").onfocus = () => loadPlaces().catch(() => {});
$("town").oninput = async () => {
  const typed = $("town").value;
  if (!typed.trim()) return useTown(null);
  try {
    const places = await loadPlaces();
    if ($("town").value !== typed) return;
    $("towns").replaceChildren(...suggestTowns(places, typed).map(p => el("option", {value:p.name})));
    const found = findTown(places, typed);
    if (found && found.name === typed) useTown(found);
  } catch { say("The list of towns could not be loaded. Try again."); }
};
// On leaving the box, "levis" becomes Lévis, and an unknown name is pointed out.
$("town").onchange = async () => {
  const typed = $("town").value;
  if (!typed.trim()) return;
  try {
    const found = findTown(await loadPlaces(), typed);
    if (found) useTown(found);
    else { $("town").setCustomValidity("Choose a Quebec town from the list."); $("town").reportValidity(); }
  } catch {}
};
FILTERS.forEach(id => $(id).addEventListener("input", () => { shown = 40; draw(); }));
$("moreFields").onclick = () => { allFields = !allFields; draw(); };
$("showProfile").onclick = () => openProfile($("profile").hidden);
$("cvFile").onchange = e => { const f = e.target.files[0]; if (f) readCv(() => readFile(f)); e.target.value = ""; };
$("cvRead").onclick = () => readCv(async () => checkText($("cvText").value));
$("sample").onclick = () => readCv(async () => SAMPLE);
const drop = $("drop");
for (const type of ["dragover", "dragleave", "drop"]) drop.addEventListener(type, e => { e.preventDefault(); drop.classList.toggle("over", type === "dragover"); if (type === "drop" && e.dataTransfer.files[0]) { const f = e.dataTransfer.files[0]; readCv(() => readFile(f)); } });
$("profile").onsubmit = e => {
  e.preventDefault(); const f = e.target.elements;
  const ticked = name => [...e.target.querySelectorAll(`[name=${name}]:checked`)].map(x => x.value);
  const kept = useProfile({years:+f.years.value, education:+f.education.value, french:f.french.value, english:f.english.value, skills:ticked("skill"), background:{worked:ticked("worked"), studied:ticked("studied")}});
  openProfile(false); say(kept ? "Profile saved in this browser" : "This browser is blocking storage, so your profile will be forgotten when you leave"); $("fieldsTitle").scrollIntoView({behavior:"smooth"});
};
$("clear").onclick = $("forget").onclick = () => { useProfile(null); try { localStorage.removeItem("jobs.profile"); } catch {} useTown(null); fillProfile(); $("cvResult").hidden = true; openProfile(false); say("Profile cleared"); };

try {
  const response = await fetch("data/jobs.json", {cache:"no-cache"});
  if (!response.ok) throw Error(response.status);
  data = await response.json();
  fillProfile(); drawSaved(); rescore(); draw();
  say(`${data.jobs.length} open jobs, updated ${new Date(data.updated).toLocaleDateString("en-CA", {month:"long", day:"numeric", year:"numeric"})}. ${data.hidden ? data.hidden + " mass-posted ads hidden." : ""}`);
} catch (error) { say("The jobs could not be loaded. Refresh the page to try again."); console.error(error); }
