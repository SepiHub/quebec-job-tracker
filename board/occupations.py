"""Which occupations the board collects, by 2021 National Occupational
Classification code, and the field each one belongs to."""

TECH = "tech"  # sorted into finer fields by title, see read_ads.field_of
HEALTH, EDUCATION, SOCIAL = "Health care", "Education and childcare", "Social services"
ENGINEERING, FINANCE, OFFICE = "Engineering and automation", "Accounting and finance", "Office and administration"

FIELDS = {
    TECH: "21210 21211 21220 21221 21222 21223 21230 21231 21232 21233 21234 22220 22221 22222",
    HEALTH: "31103 31112 31120 31121 31200 31202 31203 31204 31301 31302 32100 32101 32102 32103 32104 32109 32111"
            " 32120 32121 32122 32123 32124 32129 33100 33101 33102 33103 33109",
    EDUCATION: "41201 41210 41220 41221 41320 41405 42202 42203 43100 43109",
    SOCIAL: "41300 41301 41321 42201",
    ENGINEERING: "21300 21301 21310 21311 21320 21321 21322 21399 22212 22300 22301 22302 22310 22311 22312"
                 " 72400 72422",
    FINANCE: "11100 11101 11102 11109 12200 13102",
    OFFICE: "11200 12100 12101 13100 13110 13111 13112 14100 14101 14111",
}
FIELD_OF_CODE = {code: field for field, codes in FIELDS.items() for code in codes.split()}

NURSE, PRACTICAL_NURSE = "Nurse licence (OIIQ)", "Practical nurse licence (OIIAQ)"
NURSE_PRACTITIONER, HEALTH_ORDER = "Nurse practitioner certificate (IPS)", "Health professional licence"
TEACHING, ENGINEER = "Teaching licence", "Engineer licence (OIQ)"

# What an occupation always needs, even when the ad doesn't spell it out.
ALWAYS_NEEDS = {
    "31301": ["Nursing", NURSE], "31302": ["Nursing", NURSE_PRACTITIONER], "32101": ["Nursing", PRACTICAL_NURSE],
    **{code: [HEALTH_ORDER] for code in "31103 31112 31120 31121 31200 31202 31203 32111 32120 32121 32103".split()},
    "33102": ["Patient care"], "33100": ["Dental care"], "32111": ["Dental care", HEALTH_ORDER], "33103": ["Pharmacy"],
    "32124": ["Pharmacy"], "31120": ["Pharmacy", HEALTH_ORDER], "31202": ["Rehabilitation", HEALTH_ORDER],
    "31203": ["Rehabilitation", HEALTH_ORDER], "32102": ["First aid / CPR"], "32120": ["Laboratory work", HEALTH_ORDER],
    "41210": ["Teaching"], "41220": ["Teaching", TEACHING], "41221": ["Teaching", TEACHING], "43100": ["Special needs support"],
    "42202": ["Early childhood education"], "42203": ["Special needs support"], "43109": ["Teaching"],
    "41300": ["Counselling and support"], "41301": ["Counselling and support"], "42201": ["Counselling and support"],
    **{code: [ENGINEER] for code in "21300 21301 21310 21320 21321 21322 21399".split()},
    "22310": ["Electrical / electronics"], "22312": ["Instrumentation and control"], "22311": ["Electrical / electronics"],
    "72400": ["Industrial maintenance"], "72422": ["Electrical / electronics"], "22212": ["AutoCAD / drafting"],
    "11100": ["Accounting / finance"], "12200": ["Accounting / finance"], "13102": ["Payroll"],
    "11200": ["Human resources"], "12101": ["Human resources"], "13110": ["Office administration"],
    "13100": ["Office administration"], "12100": ["Office administration"], "14100": ["Office administration"],
}
