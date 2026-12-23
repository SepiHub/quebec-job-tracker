"""Read what a job ad asks for: skills, years, education, languages, field.

The website compares these facts with a visitor's profile (docs/scoring.js).
"""
import re

# name: (pattern, weight). Weight 1 is a hard skill, 0.4 a common or soft one.
SKILLS = {
    "SQL": (r"\bSQL\b|T-SQL|PL/SQL", 1), "SQL Server": (r"SQL Server|\bMS ?SQL\b|\bSSMS\b", 1),
    "Oracle": (r"\bOracle\b", 1), "PostgreSQL": (r"Postgre\w*", 1), "MySQL": (r"MySQL|MariaDB", 1),
    "SQLite": (r"SQLite", 1), "MongoDB": (r"MongoDB|NoSQL", 1),
    "C#": (r"\bC ?#|\bCSharp\b", 1), ".NET": (r"\.NET\b|\bASP\b|dotnet", 1),
    "Java": (r"\bJava\b", 1), "Python": (r"\bPython\b", 1), "PHP": (r"\bPHP\b", 1),
    "C / C++": (r"\bC\+\+|\bC/C", 1), "JavaScript": (r"JavaScript|\bJS\b", 1),
    "TypeScript": (r"TypeScript", 1), "HTML / CSS": (r"\bHTML5?\b|\bCSS3?\b", 1),
    "React": (r"\bReact(?:\.?js)?\b", 1), "Angular": (r"\bAngular\w*", 1), "Vue": (r"\bVue(?:\.?js)?\b", 1),
    "Node.js": (r"\bNode(?:\.?js)?\b", 1), "Go": (r"\bGolang\b", 1), "Ruby": (r"\bRuby\b", 1),
    "COBOL / mainframe": (r"COBOL|mainframe|système central|\bz/OS\b", 1), "VB / VBA macros": (r"\bVBA?\b|Visual Basic|\bmacros?\b", 1),
    "MS Access": (r"(?:MS|Microsoft) Access|(?:SQL|Excel|Word), Access\b|\bAccess, (?:Excel|Word|SQL)", 1), "Lua": (r"\bLua\b", 1),
    "Unity / game engines": (r"\bUnity\b|\bUnreal\b|jeux? vid[eé]o|video games?", 1),
    "3D modelling": (r"mod[eé]lisation 3D|3D model\w*|\bBlender\b|\bMaya\b", 1),
    "Flutter / Dart": (r"\bFlutter\b|\bDart\b", 1), "Mobile apps": (r"\bAndroid\b|\biOS\b|application mobile", 1),
    "REST APIs": (r"\bREST(?:ful)?\b|\bAPIs?\b", 1), "Git": (r"\bGit(?:Hub|Lab)?\b", 1),
    "CI/CD / DevOps": (r"\bCI/CD\b|DevOps|Jenkins", 1), "Docker / Kubernetes": (r"Docker|Kubernetes|\bK8s\b", 1),
    "Automated testing": (r"tests? (?:automatis|unitaire)\w*|automated test\w*|unit test\w*", 1),
    "Power BI": (r"Power ?BI", 1), "DAX / Power Query": (r"\bDAX\b|Power Query", 1),
    "Tableau": (r"\bTableau (?:Desktop|Server|Software)|\bTableau\b(?=[,.;/)]| (?:or|ou|and|et) )", 1),
    "Excel": (r"\bExcel\b", 0.7), "SAS": (r"\bSAS\b(?! *(?:inc|ltd))", 1), "R": (r"\bR\b(?=,| (?:or|ou|and|et) Python|/)", 1),
    "Power Automate / Apps": (r"Power (?:Automate|Apps|Platform)", 1),
    "ETL / data warehouse": (r"\bETL\b|\bELT\b|\bSSIS\b|entrepôts? de données|data warehous\w*|Informatica", 1),
    "Databricks / Snowflake": (r"Databricks|Snowflake|\bSpark\b", 1),
    "Machine learning": (r"machine learning|apprentissage (?:automatique|machine)", 1),
    "Statistics": (r"statisti\w+", 0.7), "Data modelling": (r"modélisation (?:de |des )?données|data model\w*", 1),
    "Azure": (r"\bAzure\b", 1), "AWS": (r"\bAWS\b|Amazon Web", 1), "Google Cloud": (r"\bGCP\b|Google Cloud", 1),
    "SAP": (r"\bSAP\b", 1), "ERP": (r"\bERP\b|\bPGI\b", 0.7), "Dynamics 365": (r"Dynamics", 1),
    "Salesforce / CRM": (r"Salesforce|\bCRM\b", 1), "SharePoint": (r"SharePoint", 1), "ServiceNow": (r"ServiceNow", 1),
    "Windows": (r"\bWindows\b", 0.7), "Windows Server": (r"Windows Server", 1), "Linux": (r"\bLinux\b|\bUnix\b", 1),
    "Active Directory": (r"Active Directory|\bEntra\b|Azure AD", 1),
    "Microsoft 365": (r"Microsoft 365|Office 365|\b[MO]365\b|MS Office|Microsoft Office|suite Office", 0.7),
    "PowerShell": (r"PowerShell", 1), "VMware / Hyper-V": (r"VMware|Hyper-V|virtualisation", 1),
    "Networking": (r"TCP/IP|\bDNS\b|\bDHCP\b|\bVLAN\b|\bLAN\b|routeurs?|réseautique|routers?", 1),
    "Cisco / Fortinet": (r"\bCisco\b|Fortinet|Fortigate|Palo Alto", 1), "Cybersecurity": (r"cybers[eé]curit\w+|\bSIEM\b|\bISO 27001\b|\bNIST\b", 1),
    "Hardware support": (r"imprimantes?|printers?|postes de travail|hardware|matériel informatique(?! (?:fourni|est fourni))", 0.7),
    "User support": (r"soutien (?:technique|aux utilisateurs)|support (?:technique|utilisateur)\w*|help ?desk|technical support|end[- ]user|centre de services", 0.7),
    "ITIL": (r"\bITIL\b", 1), "Jira / Confluence": (r"\bJira\b|Confluence", 0.7),
    "Agile / Scrum": (r"\bAgile\b|\bScrum\b|\bKanban\b|\bSAFe\b", 0.7),
    "Business analysis": (r"analyse d['’?]affaires|business analys\w+|besoins d['’?]affaires|business requirements|analyse fonctionnelle"
                          r"|analyste d['’?]affaires?|(?:analyse|recueil|cueillette) des besoins|processus d['’?]affaires", 1),
    "Process mapping (BPMN)": (r"\bBPMN\b|cartographie des processus|process mapping", 1),
    "Access rights": (r"\bNTFS\b|gestion des (?:acc[eè]s|droits)|access management|\bIAM\b", 1),
    "Process automation": (r"automatis\w+|automation|\bRPA\b|amélioration (?:continue|des processus)", 0.7),
    "Documentation": (r"documentation|documenter", 0.4), "Project management": (r"gestion de projets?|project management|\bPMP\b", 0.7),
    "Accounting / finance": (r"comptab\w+|accounting|états financiers|financial statements|financial model\w*", 1),
}
SKILLS = {name: (re.compile(pattern, re.I if name not in ("R", "SAS", "Go") else 0), weight)
          for name, (pattern, weight) in SKILLS.items()}

# Knowing one of these counts for part of the other.
RELATED = {
    "SQL Server": ["SQL"], "SQLite": ["SQL"], "PostgreSQL": ["SQL"], "MySQL": ["SQL"], "Oracle": ["SQL"],
    "SQL": ["SQL Server", "SQLite", "PostgreSQL", "MySQL", "Oracle"], "C#": [".NET", "Java"], ".NET": ["C#"],
    "Java": ["C#"], "TypeScript": ["JavaScript"], "React": ["JavaScript"], "Angular": ["JavaScript"],
    "Vue": ["JavaScript"], "Node.js": ["JavaScript"], "Mobile apps": ["Flutter / Dart"], "Windows Server": ["Windows"],
    "DAX / Power Query": ["Power BI"], "Tableau": ["Power BI"], "Power BI": ["Tableau", "Excel"],
    "Power Automate / Apps": ["Process automation"], "ETL / data warehouse": ["SQL"], "Data modelling": ["SQL"],
    "AWS": ["Azure"], "Azure": ["AWS"], "Hardware support": ["User support"], "PowerShell": ["Python"],
    "Dynamics 365": [".NET", "ERP"], "Microsoft 365": ["Windows", "Excel"],
}

EDUCATION = [  # (level, label, pattern)
    (5, "Doctorate", r"doctora\w+|ph\.?d"),
    (4, "Master's", r"ma[iî]trise (?:en|dans|universitaire)|master['’?]?s? degree"),
    (3, "Bachelor's", r"baccalaur[ée]at|\bBAC\b|bachelor|dipl[oô]me universitaire|university degree|dipl[oô]me d['’?][ée]tudes universitaires"),
    (2, "College (DEC/AEC)", r"\bD\.?E\.?C\.?\b|\bAEC\b|coll[ée]gia\w+|\bcollege\b|c[ée]gep|technique en informatique"),
    (1, "High school", r"\bDES\b|\bDEP\b|secondaire|secondary|high school"),
]
WORDS = {"un": 1, "une": 1, "one": 1, "deux": 2, "two": 2, "trois": 3, "three": 3, "quatre": 4, "four": 4,
         "cinq": 5, "five": 5, "six": 6, "sept": 7, "seven": 7, "huit": 8, "eight": 8, "dix": 10, "ten": 10}
NUMBER = r"(\d{1,2}|" + "|".join(WORDS) + r")"
YEARS = re.compile(NUMBER + r"\s*(?:\(\d+\)\s*)?(?:(?:à|-|–|to|ou|or)\s*" + NUMBER
                   + r"\s*(?:\(\d+\)\s*)?)?\+?\s*(?:ans|ann[ée]es?|years?|yrs)\b", re.I)
SENIOR = re.compile(r"\bsr\b|s[ée]nior|principale?\b|\blead\b|architecte?\b|\bchef\b|\bexperte?\b|manager|gestionnaire"
                    r"|directeur|director|niveau expert|\bstaff\b", re.I)
INTERN = re.compile(r"stagiaire|\bstage\b|\bintern(?:ship)?\b|\bco-?op\b|[ée]tudiant", re.I)
# Many ads lose the space after a full stop ("GitLab.Ce que nous offrons").
SENTENCE = re.compile(r"(?<=[.;!?])\s+|(?<=[A-Za-zà-ÿ)][.;!?])(?=[A-ZÀ-Ý][a-zà-ÿ])(?!Js|Net)|\s[•·-]\s")
OPTIONAL = re.compile(r"\batouts?\b|\basset\b|nice to have|un plus\b|souhait\w+|preferred|id[ée]alement", re.I)
CERTS = re.compile(r"\bCISSP\b|\bCCIE\b|\bCCNP\b|\bCCNA\b|\bCPA\b|\bCFA\b|\bCISA\b|\bCISM\b|\bPMP\b")
NOT_REMOTE = re.compile(r"(?:pas|aucun|no|not)\b[^.]{0,20}(?:t[ée]l[ée]travail|remote)", re.I)
REMOTE = re.compile(r"100 ?% (?:remote|t[ée]l[ée]travail|[àa] distance)|fully remote|enti[èe]rement [àa] distance"
                    r"|\bremote\b|t[ée]l[ée]travail|travail [àa] distance|work from home", re.I)
HYBRID = re.compile(r"hybrid\w*", re.I)

# The job's title decides its field first, because Job Bank's own category is often
# too broad ("information systems specialist"). The category is the fallback.
FIELD_TITLES = [(name, re.compile(pattern, re.I)) for name, pattern in (
    ("Cybersecurity", r"s[eé]curit[eé]|security|cyber"),
    ("Data and databases", r"donn[eé]es|\bdata\b|database|statisti|\bBI\b|business intelligence|intelligence d['’?]affaires|machine learning|actua"),
    ("Finance analysis", r"financ|investi|investment|placement|credit|cr[eé]dit|tr[eé]sorerie"),
    ("IT support and networks", r"soutien|support|help ?desk|technicien|technician|r[eé]seau|network|administrateur.{0,12}syst[eè]me|system admin|centre de services"),
    ("Programming", r"programm|d[eé]velopp|develop|software|logiciel|full[- ]?stack|back[- ]?end|front[- ]?end|\bweb\b|\.net\b"),
    ("Architecture and cloud", r"architect|cloud|infonuag|devops|infrastructure"),
    ("Business and systems analysis", r"analyst|conseill|consult|affaires|business|fonctionnel|pilote|ERP|SAP"),
)]
FIELD_CODES = {
    "11101": "Finance analysis", "21210": "Data and databases", "21211": "Data and databases",
    "21223": "Data and databases", "21220": "Cybersecurity", "22220": "IT support and networks",
    "22221": "IT support and networks", "22222": "Programming", "21230": "Programming", "21231": "Programming",
    "21232": "Programming", "21233": "Programming", "21234": "Programming",
}

LOCAL_CITY = re.compile(r"^(?:Québec|Quebec City|Lévis|Levis)\b", re.I)
LOCAL_TITLE = re.compile(r"Ville de Québec|Quebec City|région de Québec|\bLévis\b", re.I)
NEARBY = re.compile(r"^(?:L'Ancienne-Lorette|Saint-Augustin-de-Desmaures|Beaupré|Boischatel|Donnacona|Pont-Rouge"
                    r"|Saint-Raymond|Portneuf|Lac-Beauport|Stoneham|Sainte-Catherine-de-la-Jacques-Cartier|Shannon"
                    r"|Sainte-Marie|Saint-Georges|Thetford Mines|Montmagny|Saint-Henri|Saint-Anselme|Saint-Apollinaire"
                    r"|Sainte-Claire|Beauceville|Saint-Joseph-de-Beauce|Scott|Saint-Isidore|Saint-Lambert-de-Lauzon"
                    r"|Saint-Agapit|Sainte-Croix|Laurier-Station|Saint-Antoine-de-Tilly|Wendake|Neuville|Baie-Saint-Paul"
                    r"|La Malbaie|Saint-Charles-de-Bellechasse|Lac-Etchemin|Sainte-Brigitte-de-Laval)\b", re.I)

def skills_in(text):
    """Return {skill: weight}. Skills only mentioned as a bonus weigh half."""
    found = {}
    for sentence in SENTENCE.split(text):
        factor = 0.5 if OPTIONAL.search(sentence) else 1
        for name, (pattern, weight) in SKILLS.items():
            if pattern.search(sentence):
                found[name] = max(found.get(name, 0), weight * factor)
    if "Windows Server" in found and "Windows" in found and not re.search(r"Windows(?! Server)", text, re.I):
        del found["Windows"]
    return found


def years_needed(job):
    """Lowest number of years the posting accepts, or None if it doesn't say."""
    stated = job.get("experience") or ""
    if re.search(r"no experience|will train", stated, re.I):
        return 0
    if re.search(r"months?", stated) and not re.match(r"\s*[1-9]\d* years?", stated):
        return 0
    if match := re.search(r"(\d+) years?", stated):
        return int(match[1])
    text, asked = job.get("description") or "", []
    for match in YEARS.finditer(text):
        around = text[max(0, match.start() - 50):match.end() + 60]
        if not re.search(r"exp[ée]rien|experience", around, re.I):
            continue
        if re.search(r"depuis|over the|founded|fort de|plus de \d+ ans d['’?]exp[ée]rience (?:dans le march|,? notre)", around, re.I):
            continue
        number = int(match[1]) if match[1].isdigit() else WORDS[match[1].lower()]
        if number <= 15:
            asked.append(number)
    return max(asked) if asked else None


def education_needed(job):
    """Lowest accepted level (0 = not stated)."""
    text = f"{job.get('education') or ''} . {job.get('description') or ''}"
    levels = [level for level, _, pattern in EDUCATION if re.search(pattern, text, 0 if level == 1 else re.I)]
    levels = [level for level in levels if level > 1] or levels
    return min(levels, default=0)


def languages_needed(job):
    stated, text = (job.get("languages") or "").lower(), job.get("description") or ""
    french_words = len(re.findall(r"\b(?:de|des|les|et|vous|une|pour|dans|avec)\b", text))
    english_words = len(re.findall(r"\b(?:the|and|of|you|with|for|our|will)\b", text))
    bilingual = "bilingual" in stated or bool(re.search(r"\bbiling\w+", text, re.I))
    french = bilingual or "french" in stated or (not stated and french_words > english_words)
    english = bilingual or "english" in stated or (not stated and english_words > french_words) or bool(
        re.search(r"anglais[^.]{0,60}(?:requis|exig|essentiel|n[ée]cessaire)|ma[iî]trise[^.]{0,40}anglais", text, re.I))
    return french, english


def workplace(job):
    text = job.get("description") or ""
    stated = f"{job.get('workplace') or ''} "
    if re.search(r"remote|telework|virtual|home", stated, re.I):
        return "Remote"
    title = f"{job.get('source_title') or ''} {job.get('title') or ''}"
    if re.search(r"100 ?% (?:remote|t[ée]l[ée]travail)|\bremote\b|t[ée]l[ée]travail", title, re.I):
        return "Remote"
    if re.search("hybrid", stated, re.I) or HYBRID.search(text) or HYBRID.search(title):
        return "Hybrid"
    if REMOTE.search(text) and not NOT_REMOTE.search(text):
        return "Some remote"
    return "On site"


def area(job):
    title = job.get("source_title") or ""
    if LOCAL_CITY.search(job.get("city") or "") or LOCAL_TITLE.search(title):
        return "Local"
    if NEARBY.search(job.get("city") or ""):
        return "Nearby"
    return "Remote in Quebec" if workplace(job) == "Remote" else "Elsewhere in Quebec"


def field_of(job):
    for title in (job.get("source_title"), job.get("title")):
        for name, pattern in FIELD_TITLES:
            if title and pattern.search(title):
                return name
    return FIELD_CODES.get(job.get("noc"), "Business and systems analysis")


def analyse(job):
    """Return the facts about one job that the website needs."""
    title = f"{job.get('title') or ''} {job.get('source_title') or ''}"
    own_title, text = job.get("source_title") or job.get("title") or "", job.get("description") or ""
    french, english = languages_needed(job)
    return {
        "skills": skills_in(f"{title}. {text}"),
        "years": years_needed(job), "education": education_needed(job),
        "french": french, "english": english,
        "area": area(job), "work": workplace(job), "field": field_of(job),
        "senior": bool(SENIOR.search(own_title)), "intern": bool(INTERN.search(own_title)),
        "certs": sorted(set(CERTS.findall(text))), "certs_optional": bool(OPTIONAL.search(text)),
    }


def rules():
    """The lists the website shares, so there is only one copy of each."""
    return {
        "skills": {name: [pattern.pattern, bool(pattern.flags & re.I)] for name, (pattern, _) in SKILLS.items()},
        "related": RELATED,
        "education": [[level, label, pattern, level != 1] for level, label, pattern in EDUCATION],
    }
