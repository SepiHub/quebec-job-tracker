// Reads a CV (PDF, Word or text) in the browser and suggests profile values.
// Nothing here sends the CV anywhere, and the page's security policy only lets
// it talk to its own site.
import {background} from "./background.js";

const MONTHS = {jan:1, fev:2, feb:2, mar:3, avr:4, apr:4, mai:5, may:5, juin:6, jun:6, juil:7, jul:7, aou:8, aug:8, sep:9, oct:10, nov:11, dec:12};
const MONTH = side => `(?:(?<m${side}>jan|f[eé]v|feb|mars?|avr|apr|mai|may|juin|juil|june?|july?|ao[uû]|aug|sept?|oct|nov|d[eé]c)[a-zéû]*\\.?\\s*|(?<n${side}>\\d{1,2})\\s*/\\s*)?`;
const RANGE = new RegExp(MONTH(1) + "\\b(?<y1>(?:19|20)\\d\\d)\\s*(?:-|–|—|à|to|au|jusqu['’]à)\\s*(?:" + MONTH(2)
  + "(?<y2>(?:19|20)\\d\\d)\\b|(?<now>pr[eé]sent|aujourd|now|current|actuel|maintenant))", "gi");
const NOT_WORK = /^[^\p{L}]*(?:[eé]ducation|formations?|[eé]tudes|dipl[oô]mes?|projets?|(?:personal )?projects?|b[eé]n[eé]volat|volunteer\w*)(?![\p{L}]).{0,30}$/iu;
const HEADING = /^[^\p{L}]*(?:exp[eé]riences?|work|professional|employment|parcours|emplois?|comp[eé]tences|(?:technical )?skills|langues|languages|profile?|int[eé]r[eê]ts|interests|r[eé]f[eé]rences)(?![\p{L}]).{0,40}$/iu;
const FLUENT = /langue maternelle|maternelle|native|natif|mother tongue|courante?|couramment|fluent|bilingu|avanc[eé]|advanced|excellent|\bC[12]\b|full professional/i;
const WORKING = /interm[eé]diaire|intermediate|fonctionnel|working|conversation|\bB[12]\b|\bbon(?:ne)?\b|good/i;
const WEAK = /d[eé]butant|beginner|\bbasic|de base|notions|[eé]l[eé]mentaire|elementary|\bA[12]\b/i;
const PDF = "./vendor/pdfjs/";

export async function readFile(file) {
  if (file.size > 20e6) throw Error("That file is over 20 MB. Paste the text instead.");
  const data = await file.arrayBuffer(), head = new TextDecoder("latin1").decode(data.slice(0, 5)), name = file.name.toLowerCase();
  let text;
  if (head === "%PDF-") text = await readPdf(data);
  else if (name.endsWith(".docx") && head.startsWith("PK")) text = await readDocx(data);
  else if (/\.(txt|md)$/.test(name)) { try { text = new TextDecoder("utf-8", {fatal: true}).decode(data); } catch { text = new TextDecoder("windows-1252").decode(data); } }
  else throw Error("Use a PDF, a Word .docx or a .txt file, or paste the text.");
  return checkText(text);
}

export function checkText(text) {
  text = text.normalize("NFC");
  if ((text.match(/\p{L}{2,}/gu) || []).length < 30) throw Error("Almost no text found. If your CV is a scan or a picture, paste its text instead.");
  return text;
}

async function readPdf(data) {
  const pdfjs = await import(PDF + "pdf.min.mjs");
  pdfjs.GlobalWorkerOptions.workerSrc = new URL(PDF + "pdf.worker.min.mjs", import.meta.url).href;
  let pdf;
  try { pdf = await pdfjs.getDocument({data, isEvalSupported: false}).promise; }
  catch (error) { throw Error(error.name === "PasswordException" ? "That PDF has a password. Paste the text instead." : "That PDF could not be read. Paste the text instead."); }
  const pages = [];
  for (let number = 1; number <= Math.min(pdf.numPages, 20); number++) {
    const {items} = await (await pdf.getPage(number)).getTextContent();
    let page = "", last = null;
    for (const item of items) {
      // A clear jump up or down the page is a new line even when the PDF doesn't say so.
      if (last && !page.endsWith("\n") && item.str && Math.abs(item.transform[5] - last) > 4) page += "\n";
      page += item.str + (item.hasEOL ? "\n" : "");
      if (item.str) last = item.transform[5];
    }
    pages.push(page);
  }
  await pdf.destroy();
  return pages.join("\n");
}

// A .docx is a zip. Find word/document.xml in its table of contents and unpack it.
async function readDocx(data) {
  const view = new DataView(data), bytes = new Uint8Array(data), failed = Error("That Word file could not be read. Paste the text instead.");
  try {
    let end = data.byteLength - 22;
    while (end >= 0 && view.getUint32(end, true) !== 0x06054b50) end--;
    let at = view.getUint32(end + 16, true), xml = "";
    for (let left = view.getUint16(end + 10, true); left > 0; left--) {
      const method = view.getUint16(at + 10, true), size = view.getUint32(at + 20, true), full = view.getUint32(at + 24, true);
      const nameSize = view.getUint16(at + 28, true), start = view.getUint32(at + 42, true);
      const name = new TextDecoder().decode(bytes.subarray(at + 46, at + 46 + nameSize));
      if (/^word\/(document|header\d*|footer\d*)\.xml$/.test(name)) {
        if (full > 20e6) throw failed;
        const from = start + 30 + view.getUint16(start + 26, true) + view.getUint16(start + 28, true);
        const packed = new Blob([bytes.subarray(from, from + size)]);
        xml += await (method === 8 ? new Response(packed.stream().pipeThrough(new DecompressionStream("deflate-raw"))) : packed).text() + "\n";
      }
      at += 46 + nameSize + view.getUint16(at + 30, true) + view.getUint16(at + 32, true);
    }
    if (!xml) throw failed;
    // Word stores a fallback copy of every text box; reading both would count it twice.
    xml = xml.replace(/<mc:Fallback>.*?<\/mc:Fallback>/gs, "").replace(/<\/w:p>|<w:br[^>]*>/g, "\n").replace(/<w:tab\/>|<\/w:tc>/g, " ").replace(/<[^>]+>/g, "");
    return xml.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;|&apos;/g, "'").replace(/&amp;/g, "&");
  } catch { throw failed; }
}

function monthOf(groups, side, fallback) {
  if (groups["n" + side]) return Math.min(12, Math.max(1, +groups["n" + side]));
  const name = (groups["m" + side] || "").toLowerCase().normalize("NFD").replace(/\p{M}/gu, "");
  return MONTHS[name.slice(0, 4)] || MONTHS[name.slice(0, 3)] || fallback;
}

// Years covered by dated jobs, overlaps counted once. Dates under education,
// projects and volunteering don't count. Returns null when unclear.
export function yearsWorked(text, today = new Date()) {
  let counts = true;
  const kept = text.split("\n").filter(line => {
    if (NOT_WORK.test(line.trim())) counts = false; else if (HEADING.test(line.trim())) counts = true;
    return counts;
  }).join("\n");
  const now = today.getFullYear() * 12 + today.getMonth(), months = new Set();
  for (const {groups: g} of kept.matchAll(RANGE)) {
    const yearsOnly = !g.m1 && !g.n1, start = +g.y1 * 12 + monthOf(g, 1, 1) - 1;
    // "2020 - 2025" is read as five years, not six.
    const end = g.now ? now : +g.y2 * 12 + (yearsOnly ? monthOf(g, 2, 1) - 2 : monthOf(g, 2, 12) - 1);
    for (let month = start; month <= Math.min(end, now); month++) months.add(month);
  }
  if (months.size) return Math.round(months.size / 12);
  const stated = text.match(/(\d{1,2})\+?\s*(?:ans|ann[eé]es|years?)\s+(?:d['’]|of\s+)?(?:\S+\s+){0,2}exp[eé]rience/i);
  return stated ? +stated[1] : null;
}

function languageLevel(text, name) {
  for (const found of text.matchAll(new RegExp(name, "gi"))) {
    // Stop at the next language, so "French (fluent), English (basic)" stays apart.
    const from = found.index + found[0].length;
    const after = text.slice(from, from + 60).split(/\n\s*\n|fran[cç]ais|french|anglais|english|espagnol|spanish/i)[0];
    if (WEAK.test(after)) return "none";
    if (FLUENT.test(after)) return "fluent";
    if (WORKING.test(after)) return "working";
  }
  return /\bbilingu/i.test(text) ? "fluent" : "";
}

// What the CV says. Values it doesn't mention are left out.
export function suggest(text, rules) {
  const found = {skills: Object.entries(rules.skills).filter(([, [pattern, anyCase]]) => new RegExp(pattern, anyCase ? "i" : "").test(text)).map(([name]) => name)};
  const levels = rules.education.filter(([, , pattern, anyCase]) => new RegExp(pattern, anyCase ? "i" : "").test(text)).map(([level]) => level);
  const years = yearsWorked(text), french = languageLevel(text, "fran[cç]ais|french"), english = languageLevel(text, "anglais|english");
  found.background = background(text);
  if (years != null) found.years = years;
  if (levels.length) found.education = Math.max(...levels);
  if (french) found.french = french;
  if (english) found.english = english;
  return found;
}
