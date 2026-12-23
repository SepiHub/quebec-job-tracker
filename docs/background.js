// Works out which fields a CV's past job titles and studies belong to. Only the
// field names are kept, never the titles, schools or employers.
const TECH = ["Programming","Data and databases","Business and systems analysis","IT support and networks","Architecture and cloud","Cybersecurity"];
export const FIELD_NAMES = [...TECH, "Accounting and finance", "Office and administration", "Health care", "Education and childcare", "Social services", "Engineering and automation"];
// Checked in order: the first match decides.
const FIELDS = [
  ["Health care", /infirmi|\bnurs|pr[eé]pos[eé]e? aux b[eé]n|orderl|pharmac|physioth|ergoth|dentaire|dental|soins (?:de sant|infirm)|m[eé]decin|paramedic|ambulanc/i],
  ["Education and childcare", /enseign|teach|professeur|[eé]ducat(?:eur|rice)|petite enfance|early childhood|garderie/i],
  ["Social services", /travail(?:leur|leuse)? social|social work|intervenant|psycho[eé]ducat/i],
  ["Accounting and finance", /comptab|accountan|accounting|financ|\bpaie\b|payroll/i],
  ["Engineering and automation", /[eé]lectrom[eé]c|[eé]lectrotech|automatisation industrielle|industrial automation|g[eé]nie (?:m[eé]c|[eé]lec|civil|industriel|de la prod)|m[eé]canicien industriel|industrial mechanic|robotique|\bing[eé]nieure?\b(?!.{0,15}logiciel)/i],
  ["Cybersecurity", /cybers|s[eé]curit[eé] (?:informatique|de l.information)|(?:information|network) security/i],
  ["Data and databases", /analyste? (?:de |des |en )?donn[eé]es|data (?:analyst|scientist|engineer)|science des donn[eé]es|statisti|database/i],
  ["IT support and networks", /soutien (?:technique|informatique)|support (?:technique|informatique|analyst|technician)|help ?desk|technicien.{0,8}(?:informatique|r[eé]seau)|r[eé]seautique|administrateur.{0,10}syst/i],
  ["Programming", /programm|d[eé]velopp(?:eur|euse|ement (?:logiciel|web))|developer|g[eé]nie logiciel|software/i],
  ["Business and systems analysis", /analyste|analyst\b/i],
  ["Office and administration", /adjointe? admin|secr[eé]ta|administrative assistant|bureautique|ressources humaines|human resources|r[eé]ceptionn/i],
];
const COMPUTING = /informatique|computer science|technologies? de l.information|information technology/i;
const field = line => FIELDS.find(([, p]) => p.test(line))?.[0];
const STUDY = /^[^\p{L}]*(?:[eé]ducation|formations?|[eé]tudes|dipl[oô]mes?)(?![\p{L}]).{0,30}$/iu;
const WORK = /^[^\p{L}]*(?:exp[eé]riences?|work|professional|employment|emplois?|parcours)(?![\p{L}]).{0,40}$/iu;
const OTHER = /^[^\p{L}]*(?:projets?|projects?|b[eé]n[eé]vol|volunteer|comp[eé]tences|(?:technical )?skills|langues|languages|profile?|objecti|int[eé]r|interests|r[eé]f)[^.]{0,40}$/iu;

const DATED = /(?:19|20)\d\d/;
// A line with only dates, such as "janvier 2020 - présent".
const ONLY_DATES = line => DATED.test(line) && !/\p{L}{3,}/u.test(line.replace(/\p{L}+\.?\s*(?=(?:19|20)\d\d)/gu, "").replace(/pr[eé]sent|aujourd.hui|now|current|actuel\w*|maintenant/gi, ""));

export function background(text) {
  let part = "work";
  const worked = new Set(), studied = new Set(), lines = text.split("\n").map(line => line.trim()).filter(Boolean);
  lines.forEach((line, i) => {
    if (STUDY.test(line)) part = "study";
    else if (WORK.test(line)) part = "work";
    else if (OTHER.test(line)) part = "";
    else if (part === "study") {
      const name = field(line);
      if (name) studied.add(name);
      // General computing studies lead to both.
      else if (COMPUTING.test(line)) studied.add("Programming").add("IT support and networks");
    } else if (part === "work" && line.length < 90 && /^[\p{L}\d]/u.test(line)) {
      // A job title has its dates on the same line or on the one just before or after.
      const name = field(line);
      if (name && (DATED.test(line) || ONLY_DATES(lines[i - 1] || "") || (/^\p{Lu}/u.test(line) && DATED.test(lines[i + 1] || "") && !field(lines[i + 1])))) worked.add(name);
    }
  });
  return {worked: [...worked], studied: [...studied]};
}

// 1 = worked in it, 0.8 = studied it, 0.5 = another tech field, 0 = neither.
// Null when the profile has no background, so that nothing is counted.
export function fit(name, {worked = [], studied = []} = {}) {
  if (!worked.length && !studied.length) return null;
  if (worked.includes(name)) return 1;
  if (studied.includes(name)) return 0.8;
  return TECH.includes(name) && [...worked, ...studied].some(other => TECH.includes(other)) ? 0.5 : 0;
}
