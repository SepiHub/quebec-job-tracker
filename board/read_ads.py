"""Read what a job ad asks for: skills, years, education, languages, field.

The website compares these facts with a visitor's profile (docs/scoring.js).
"""
import re

from occupations import (ALWAYS_NEEDS, EDUCATION as SCHOOLS, ENGINEER, ENGINEERING, FIELD_OF_CODE, FINANCE, HEALTH,
                         HEALTH_ORDER, NURSE, NURSE_PRACTITIONER, OFFICE, PRACTICAL_NURSE, SOCIAL, TEACHING, TECH)
from places import locate

NURSING = [NURSE, PRACTICAL_NURSE, NURSE_PRACTITIONER]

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
    "REST APIs": (r"\bRESTful\b|\bREST[ /-](?:APIs?|services?|web)|(?:services?|web|SOAP)[ /,]+REST\b|\bAPIs?\b", 1), "Git": (r"\bGit(?:Hub|Lab)?\b", 1),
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
    "Agile / Scrum": (r"\bAgile\b|\bScrum\b|\bKanban\b|Scaled Agile", 0.7),
    "Business analysis": (r"analyse d['’?]affaires|business analys\w+|besoins d['’?]affaires|business requirements|analyse fonctionnelle"
                          r"|analyste d['’?]affaires?|(?:analyse|recueil|cueillette) des besoins|processus d['’?]affaires", 1),
    "Process mapping (BPMN)": (r"\bBPMN\b|cartographie des processus|process mapping", 1),
    "Access rights": (r"\bNTFS\b|gestion des (?:acc[eè]s|droits)|access management|\bIAM\b", 1),
    "Process automation": (r"automatis\w+|automation|\bRPA\b|amélioration (?:continue|des processus)", 0.7),
    "Documentation": (r"documentation|documenter", 0.4), "Project management": (r"gestion de projets?|project management|\bPMP\b", 0.7),
    # Accounting and office
    "Accounting / finance": (r"comptab\w+|accounting|états financiers|financial statements|financial model\w*", 1),
    "Payroll": (r"\bpayroll\b|service de (?:la )?paie|(?:traitement|gestion) (?:de la|des) paies?|\bpaies\b", 1),
    "Accounts payable / receivable": (r"comptes (?:payables?|recevables?|fournisseurs|clients|à payer|à recevoir)|accounts? (?:payable|receivable)", 1),
    "Taxes": (r"\bimpôts?\b|fiscalit\w+|\btax(?:es|ation)\b|\bTPS\b|\bTVQ\b", 1),
    "Accounting software": (r"QuickBooks|\bAcomba\b|\bSage (?:50|300|Intacct)|Simple Comptable|Simply Accounting|\bAvantage\b", 1),
    "Human resources": (r"ressources humaines|human resources|recrutement|recruit\w+|dotation|relations de travail|labou?r relations", 1),
    "Office administration": (r"adjointe? administrati\w+|administrative assistant|secr[eé]tar\w+|soutien administratif|travail de bureau|clerical|commis de bureau|office administration", 1),
    "Scheduling": (r"gestion d['’?]agendas?|prise de rendez-vous|appointments|scheduling|horaires de travail", 0.7),
    "Data entry": (r"saisie de données|entrée de données|data entry", 0.7),
    "Customer service": (r"service (?:à la|aux?) client\w*|customer service|client service|accueil des? (?:clients|visiteurs)|réceptionn\w+|reception\w*", 0.7),
    # Health
    "Patient care": (r"soins (?:de base|d['’?]hygiène|aux (?:patients|résidents|usagers|bénéficiaires)|personnels)|patient care|personal care|bedside|préposée? aux bénéficiaires|orderl(?:y|ies)|nurse aide", 1),
    "Nursing": (r"soins infirmiers|infirmi[eè]re?s?\b|\bnurs(?:e|es|ing)\b(?! aide)", 1),
    NURSE: (r"\bOIIQ\b|registered nurse|infirmi[eè]re? (?:clinicien|autorisé)\w*", 1),
    PRACTICAL_NURSE: (r"\bOIIAQ\b|infirmi[eè]re?s? auxiliaire|(?:licensed|registered) (?:practical nurse|nursing assistant)", 1),
    NURSE_PRACTITIONER: (r"infirmi[eè]re? praticien\w*|nurse practitioner|\bIPSPL\b", 1),
    HEALTH_ORDER: (r"permis d['’?]exercice|membre (?:en règle )?(?:de l['’?]|d['’?]un )ordre (?:professionnel|des (?!ing|infirm|comptab|CRHA))|professional order|\bOPPQ\b|\bOEQ\b|\bOPQ\b|\bOHDQ\b", 1),
    "First aid / CPR": (r"\bRCR\b|\bCPR\b|premiers? (?:soins|secours)|first aid", 0.7),
    "Safe patient handling (PDSB)": (r"\bPDSB\b|déplacement sécuritaire des bénéficiaires|patient (?:transfer|handling|lift)\w*", 1),
    "Medication": (r"administration (?:de|des) médicaments|distribution de médicaments|administer(?:ing)? medications?|medication administration", 1),
    "Long-term and senior care": (r"\bCHSLD\b|soins de longue durée|long-term care|résidences? (?:pour|de) (?:aînés|personnes âgées|retraités)|personnes âgées|\bseniors?['’]? (?:residence|care|home)|elderly", 1),
    "Home care": (r"soins à domicile|(?:soutien|maintien) à domicile|home care", 1),
    "Mental health": (r"santé mentale|mental health", 1),
    "Dental care": (r"(?:hygiéniste|assistante?|clinique|cabinet|centre) dentaire|dental (?:clinic|office|assistant|hygien\w*|care)|dentist\w*", 1), "Pharmacy": (r"pharmac\w+", 1),
    "Rehabilitation": (r"physioth\w+|ergoth\w+|réadaptation|rehabilitat\w+|occupational therap\w+|kinésiolog\w+", 1),
    "Laboratory work": (r"laboratoires?\b|laborator(?:y|ies)\b|prélèvements?|blood samples?", 1),
    "Infection control": (r"prévention des infections|infection (?:control|prevention)|stérilis\w+|sterili[sz]\w+", 1),
    "Medical records": (r"dossiers? médica\w+|medical records?|\bDMÉ\b|\bEMR\b|dossiers patients", 1),
    # Education and social services
    "Teaching": (r"enseign\w+|\bteach(?:er|ers|ing)?\b|professeure?s?\b|chargée? de cours", 1),
    TEACHING: (r"brevet d['’?]enseign\w+|autorisation (?:provisoire )?d['’?]enseigner|qualification légale|teaching (?:licen[cs]e|certificate|diploma)", 1),
    "Lesson planning": (r"planifi\w+ (?:de |des |les )?(?:cours|leçons|activités)|lesson plan\w*|planification pédagogique|matériel (?:pédagogique|didactique)|(?:teaching|course) materials?", 1),
    "Classroom management": (r"gestion de (?:la )?classe|classroom management", 1),
    "Early childhood education": (r"petite enfance|early childhood|\bCPE\b|garderies?\b|services? de garde|child ?care|daycare", 1),
    "Special needs support": (r"besoins particuliers|special needs|éducat\w+ spécialisée?s?|special education|\bTSA\b|autis\w+|\bdéficience|(?:students|children|clients) with (?:\w+ )?disabilit\w+", 1),
    "Training adults": (r"formation (?:aux|des|d['’?]) ?(?:adultes|employés|utilisateurs)|formateur|formatrice|train(?:ing)? (?:staff|employees|users|adults)", 0.7),
    "Counselling and support": (r"intervention (?:psychosociale|sociale|clinique|individuelle)|intervenante?s?\b|relation d['’?]aide|counsel\w+|social work\w*|travail(?:leur|leuse)? social\w*", 1),
    "Case management": (r"plans? d['’?]intervention|gestion de cas|case management|intervention plans?", 1),
    "Crisis intervention": (r"intervention (?:de|en situation de) crise|gestion de crises?|crisis (?:intervention|management)", 1),
    "Addiction support": (r"dépendances (?:aux|à)\b|toxicomanie|addiction\w*|substance (?:use|abuse)", 1),
    "Community work": (r"organismes? communautaires?|milieu communautaire|community (?:organi[sz]ation|outreach|services?)", 0.7),
    # Engineering and automation
    ENGINEER: (r"\bOIQ\b|ordre des ingénieurs|professional engineer\b|\bP\. ?Eng\b", 1),
    "PLC programming": (r"\bPLCs?\b|automates? programmables?|programmation d['’?]automates?|Allen[- ]Bradley|RSLogix|Studio 5000|TIA Portal|ladder logic", 1),
    "HMI / SCADA": (r"\bSCADA\b|\bHMI\b|\bIHM\b|interfaces? opérateurs?|FactoryTalk|Wonderware|Ignition", 1),
    "Robotics": (r"robotique|robotics|robots?\b|\bFanuc\b|\bKUKA\b|\bABB\b", 1),
    "Industrial automation": (r"automatisation (?:industrielle|de procédés)|contrôle de procédés|industrial automation|process control|automated (?:production|equipment|systems)|génie de la production automatisée", 1),
    "Electrical / electronics": (r"électri(?:que|cité|cien)\w*|électroni\w+|electric\w*|electroni\w+|électroméca\w+|electromechanic\w*|électrotechnique", 1),
    "Instrumentation and control": (r"instrumentation|régulation|capteurs|calibrat\w+|étalonnage", 1),
    "Hydraulics / pneumatics": (r"hydrauli\w+|pneumati\w+", 1),
    "Industrial maintenance": (r"(?:maintenance|entretien) (?:préventi\w+|industriel\w*|mécanique|de la machinerie|des équipements)|preventive maintenance|industrial (?:maintenance|mechanic\w*)|mécanique industrielle|millwright", 1),
    "AutoCAD / drafting": (r"AutoCAD|\bCAO\b|\bDAO\b|\bCAD\b|dessin (?:technique|industriel)|drafting|\bRevit\b", 1),
    "SolidWorks / 3D CAD": (r"SolidWorks|\bCATIA\b|\bInventor\b|\bCreo\b", 1),
    "Reading plans / schematics": (r"lecture (?:de|des) (?:plans|schémas)|lire (?:des|les) (?:plans|schémas)|blueprints?|schematics?|technical drawings", 1),
    "Machining / CNC": (r"\bCNC\b|usinage|machining|machiniste|\bG-code\b", 1), "Welding": (r"soud(?:age|ure|eur|euse)\b|\bweld\w*", 1),
    "Lean / Six Sigma": (r"\bLean\b|Six Sigma|\bKaizen\b|\b5S\b", 1),
    "Quality control": (r"contrôle de (?:la )?qualité|assurance[- ]qualité|quality (?:control|assurance)|\bISO 9001\b", 0.7),
    "Health and safety": (r"\bSST\b|santé(?: et| et la)? sécurité|\bCNESST\b|occupational health|safety (?:standards|procedures|regulations)", 0.7),
    # General
    "Team supervision": (r"supervis\w+|gestion d['’?](?:équipe|une équipe)|team lead\w*|encadrement", 0.7),
}
SKILLS = {name: (re.compile(pattern, re.I if name not in ("R", "SAS", "Go") else 0), weight)
          for name, (pattern, weight) in SKILLS.items()}

# These only count in their own fields. Elsewhere the same words mean something
# else: software "dépendances", a dental plan, or "Lean" in an IT ad.
CARE = {HEALTH, SOCIAL, SCHOOLS}
SECTORS = [
    ({TECH, FINANCE, OFFICE, ENGINEERING}, ["Agile / Scrum", "REST APIs"]),
    ({FINANCE, OFFICE}, ["Payroll", "Accounts payable / receivable", "Taxes", "Accounting software", "Human resources"]),
    ({FINANCE, OFFICE, HEALTH, SCHOOLS, SOCIAL}, ["Office administration", "Scheduling", "Data entry", "Customer service"]),
    ({HEALTH}, ["Nursing", *NURSING, HEALTH_ORDER, "Dental care", "Pharmacy", "Laboratory work", "Infection control",
                "Medical records", "Medication", "Safe patient handling (PDSB)"]),
    (CARE, ["Patient care", "First aid / CPR", "Long-term and senior care", "Home care", "Mental health", "Rehabilitation",
            "Early childhood education", "Special needs support", "Counselling and support", "Case management",
            "Crisis intervention", "Addiction support", "Community work"]),
    ({SCHOOLS}, ["Teaching", TEACHING, "Lesson planning", "Classroom management"]),
    ({ENGINEERING}, [ENGINEER, "PLC programming", "HMI / SCADA", "Robotics", "Industrial automation", "Electrical / electronics",
                     "Instrumentation and control", "Hydraulics / pneumatics", "Industrial maintenance", "AutoCAD / drafting",
                     "SolidWorks / 3D CAD", "Reading plans / schematics", "Machining / CNC", "Welding", "Lean / Six Sigma",
                     "Quality control", "Health and safety"]),
]
SECTOR_FIELDS = set().union(*(fields for fields, _ in SECTORS))
SECTOR_OF = {name: fields for fields, names in SECTORS for name in names}
BENEFITS = re.compile(r"\b(?:Health|Financial|Long term|Other) benefits: .*", re.S)

# Knowing one of these counts for part of the other.
RELATED = {
    PRACTICAL_NURSE: [NURSE, NURSE_PRACTITIONER], NURSE: [NURSE_PRACTITIONER],
    "SQL Server": ["SQL"], "SQLite": ["SQL"], "PostgreSQL": ["SQL"], "MySQL": ["SQL"], "Oracle": ["SQL"],
    "SQL": ["SQL Server", "SQLite", "PostgreSQL", "MySQL", "Oracle"], "C#": [".NET", "Java"], ".NET": ["C#"],
    "Java": ["C#"], "TypeScript": ["JavaScript"], "React": ["JavaScript"], "Angular": ["JavaScript"],
    "Vue": ["JavaScript"], "Node.js": ["JavaScript"], "Mobile apps": ["Flutter / Dart"], "Windows Server": ["Windows"],
    "DAX / Power Query": ["Power BI"], "Tableau": ["Power BI"], "Power BI": ["Tableau", "Excel"],
    "Power Automate / Apps": ["Process automation"], "ETL / data warehouse": ["SQL"], "Data modelling": ["SQL"],
    "AWS": ["Azure"], "Azure": ["AWS"], "Hardware support": ["User support"], "PowerShell": ["Python"],
    "Safe patient handling (PDSB)": ["Patient care"], "Home care": ["Patient care"], "Long-term and senior care": ["Patient care"],
    "Medication": ["Nursing"], "Patient care": ["Nursing"], "Lesson planning": ["Teaching"], "Classroom management": ["Teaching"],
    "Special needs support": ["Early childhood education"], "Case management": ["Counselling and support"],
    "Crisis intervention": ["Counselling and support"], "HMI / SCADA": ["PLC programming"],
    "Industrial automation": ["PLC programming"], "Instrumentation and control": ["PLC programming", "Electrical / electronics"],
    "SolidWorks / 3D CAD": ["AutoCAD / drafting"], "AutoCAD / drafting": ["SolidWorks / 3D CAD"],
    "Accounts payable / receivable": ["Accounting / finance"], "Accounting software": ["Accounting / finance"],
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

# A tech job's title decides its field first, because Job Bank's own category is often
# too broad ("information systems specialist"). The category is the fallback.
FIELD_TITLES = [(name, re.compile(pattern, re.I)) for name, pattern in (
    ("Cybersecurity", r"s[eé]curit[eé]|security|cyber"),
    ("Data and databases", r"donn[eé]es|\bdata\b|database|statisti|\bBI\b|business intelligence|intelligence d['’?]affaires|machine learning|actua"),
    (FINANCE, r"financ|investi|investment|placement|credit|cr[eé]dit|tr[eé]sorerie"),
    ("IT support and networks", r"soutien|support|help ?desk|technicien|technician|r[eé]seau|network|administrateur.{0,12}syst[eè]me|system admin|centre de services"),
    ("Programming", r"programm|d[eé]velopp|develop|software|logiciel|full[- ]?stack|back[- ]?end|front[- ]?end|\bweb\b|\.net\b"),
    ("Architecture and cloud", r"architect|cloud|infonuag|devops|infrastructure"),
    ("Business and systems analysis", r"analyst|conseill|consult|affaires|business|fonctionnel|pilote|ERP|SAP"),
)]
TECH_CODES = {
    "21210": "Data and databases", "21211": "Data and databases", "21223": "Data and databases",
    "21220": "Cybersecurity", "22220": "IT support and networks", "22221": "IT support and networks",
    "21221": "Business and systems analysis", "21222": "Business and systems analysis",
}

TOWN_TITLE = re.compile(r"(?:Ville|région) de ((?:[A-ZÀ-Ý][\w'’.]*[- ]?)+)")
# Occupations that need a licence: without it, an application is rarely considered.
LICENCES = [*NURSING, HEALTH_ORDER, TEACHING, ENGINEER]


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


def place_of(job):
    """The town the work is in. Some firms list their own office instead of the client's."""
    title = job.get("source_title") or ""
    if "Quebec City" in title:
        return "Québec"
    found = TOWN_TITLE.search(title)
    words = found[1].split() if found else []
    while words:  # "Ville de Québec Analyste" is Québec
        name = " ".join(words).strip("-. ")
        if locate(name):
            return name
        words.pop()
    return job.get("city") or ""


ENGINEER_TITLE = re.compile(r"^ing[ée]nieure?\b|\bengineer$", re.I)


def field_of(job):
    field = FIELD_OF_CODE.get(job.get("noc"), TECH)
    if field != TECH:
        # Job Bank sometimes files engineers under an unrelated occupation.
        titles = (job.get("source_title"), job.get("title"))
        return ENGINEERING if any(ENGINEER_TITLE.search(title or "") for title in titles) else field
    for title in (job.get("source_title"), job.get("title")):
        for name, pattern in FIELD_TITLES:
            if title and pattern.search(title):
                return name
    return TECH_CODES.get(job.get("noc"), "Programming")


def analyse(job):
    """Return the facts about one job that the website needs."""
    title = f"{job.get('title') or ''} {job.get('source_title') or ''}"
    own_title, text = job.get("source_title") or job.get("title") or "", job.get("description") or ""
    french, english = languages_needed(job)
    field = field_of(job)
    sector = field if field in SECTOR_FIELDS else TECH
    skills = {name: weight for name, weight in skills_in(f"{title}. {BENEFITS.sub('', text)}").items()
              if sector in SECTOR_OF.get(name, {sector})}
    # Ads often name other nurses on the team, so the occupation decides the licence.
    skills = {name: weight for name, weight in skills.items() if name not in NURSING}
    skills.update((name, 1) for name in ALWAYS_NEEDS.get(job.get("noc"), [])
                  if FIELD_OF_CODE[job["noc"]] in (field, TECH))
    town = place_of(job)
    return {
        "skills": skills,
        "years": years_needed(job), "education": education_needed(job),
        "french": french, "english": english,
        "place": town, "at": locate(town), "work": workplace(job), "field": field,
        "senior": bool(SENIOR.search(own_title)), "intern": bool(INTERN.search(own_title)),
        "certs": sorted(set(CERTS.findall(text))), "certs_optional": bool(OPTIONAL.search(text)),
    }


def rules():
    """The lists the website shares, so there is only one copy of each."""
    return {
        "skills": {name: [pattern.pattern, bool(pattern.flags & re.I)] for name, (pattern, _) in SKILLS.items()},
        "related": RELATED, "licences": LICENCES,
        "education": [[level, label, pattern, level != 1] for level, label, pattern in EDUCATION],
    }
