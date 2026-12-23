"""Checks the website in Chrome. Needs `pip install playwright`; skipped without it."""
import functools
import io
from datetime import date, timedelta
import re
import threading
import unittest
import zipfile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    from playwright.sync_api import expect, sync_playwright
except ImportError:
    raise unittest.SkipTest("playwright is not installed")

DOCS = Path(__file__).parent.parent / "docs"
FRENCH = """Alex Tremblay
Expérience professionnelle
Programmeur-analyste, Acme            janvier 2020 à mars 2023
Développement en C# et .NET, base de données MS SQL, macros Excel
Analyste d'affaires, Beta           mars 2022 - juin 2025
Automatisation de processus, soutien aux utilisateurs
Formation
DEC en informatique, Cégep            2015 - 2018
Langues
Français : langue maternelle
Anglais : intermédiaire
"""
JOB = {"skills": {"C#": 1, ".NET": 1, "SQL": 1, "Git": 1}, "years": 3, "education": 2, "french": True, "english": False,
       "work": "On site", "senior": False, "intern": False, "certs": [], "certs_optional": False}
ME = {"years": 5, "education": 2, "french": "fluent", "english": "fluent", "skills": ["C#", ".NET", "SQL", "Git"]}


def docx(text):
    out = io.BytesIO()
    body = "".join(f"<w:p><w:r><w:t>{line}</w:t></w:r></w:p>" for line in text.splitlines())
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", f"<w:document>{body}</w:document>")
    return out.getvalue()


class Quiet(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".mjs": "text/javascript"}

    def log_message(self, *args):
        pass


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(DOCS)))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}/"
        cls.play = sync_playwright().start()
        cls.browser = cls.play.chromium.launch(channel="chrome")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close(), cls.play.stop(), cls.server.shutdown(), cls.server.server_close()

    def setUp(self):
        self.context = self.browser.new_context()
        self.addCleanup(self.context.close)
        self.page, self.errors, self.requests = self.context.new_page(), [], []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page.on("console", lambda line: line.type == "error" and self.errors.append(line.text))
        self.page.on("request", self.requests.append)
        self.page.goto(self.url)
        self.page.wait_for_selector(".job")

    def score(self, job=None, me=None):
        return self.page.evaluate("async ([job, me]) => (await import('./scoring.js')).score(job, me, {licences: ['Nurse licence (OIIQ)']})",
                                  [{**JOB, **(job or {})}, {**ME, **(me or {})}])

    def suggest(self, text):
        return self.page.evaluate("async text => (await import('./cv.js')).suggest(text, (await (await fetch('data/jobs.json')).json()).rules)", text)

    def read_cv(self, name, data):
        self.page.set_input_files("#cvFile", {"name": name, "mimeType": "", "buffer": data})
        expect(self.page.locator("#cvResult")).to_have_text(re.compile(r"^(?!Reading…).+", re.S))
        return self.page.inner_text("#cvResult")

    def test_odds(self):
        self.assertGreaterEqual(self.score()["match"], 85)
        self.assertEqual(self.score()["odds"], "Good")
        self.assertEqual(self.score({"years": 10})["odds"], "Low")
        self.assertEqual(self.score({"work": "Remote"})["odds"], "Fair")
        self.assertEqual(self.score(me={"french": "none"})["odds"], "Low")
        self.assertEqual(self.score({"skills": {**JOB["skills"], "Nurse licence (OIIQ)": 1}})["odds"], "Low")
        nothing = self.score({"skills": {}})
        self.assertEqual((nothing["match"], nothing["odds"]), (None, "Not enough info"))

    def test_cv_text(self):
        found = self.suggest(FRENCH)
        self.assertEqual((found["years"], found["education"], found["french"], found["english"]), (6, 2, "fluent", "working"))
        for skill in ("C#", ".NET", "SQL Server", "VB / VBA macros", "Business analysis", "Process automation"):
            self.assertIn(skill, found["skills"])
        self.assertNotIn("years", self.suggest("Education\nDEC 2015 - 2018"))
        # Two-column CVs come out scrambled, with work dates under another heading.
        self.assertEqual(self.suggest("Expériences de travail\nAnalyste 2022-2025\n.COMPÉTENCES TECHNIQUES\nC#\nProgrammeur\n2020-2021")["years"], 4)
        self.assertEqual(set(self.suggest("Worked with Python.")), {"skills", "background"})

    def test_background(self):
        read = lambda text: self.suggest(text)["background"]
        self.assertEqual(read("Infirmière auxiliaire\n2019 - 2025\nFormation\nDEP Soins infirmiers"), {"worked": ["Health care"], "studied": ["Health care"]})
        self.assertEqual(read("Work experience\nJan 2020 - present\nAccountant\nAcme\nEducation\nBachelor of Computer Science"),
                         {"worked": ["Accounting and finance"], "studied": ["Programming", "IT support and networks"]})
        self.assertEqual(read("Objectif : analyste\nProjets\nProgrammeur 2020"), {"worked": [], "studied": []})
        job, me = {"field": "Programming"}, lambda **found: {"background": {"worked": [], "studied": [], **found}}
        scores = [self.score(job, me(**found))["match"] for found in ({"worked": ["Programming"]}, {"studied": ["Programming"]}, {"worked": ["Cybersecurity"]}, {"worked": ["Health care"]})]
        self.assertEqual(scores, sorted(set(scores), reverse=True))
        self.assertEqual(self.score(job, me()), self.score(job))

    def test_other_professions(self):
        cases = {
            "Infirmière clinicienne au CHSLD\nMembre de l'OIIQ. Soins infirmiers, administration de médicaments, RCR": {"Nursing", "Nurse licence (OIIQ)", "Medication", "Long-term and senior care", "First aid / CPR"},
            "Enseignante au primaire, brevet d'enseignement\nGestion de classe et planification des cours": {"Teaching", "Teaching licence", "Classroom management", "Lesson planning"},
            "Technicien en automatisation industrielle\nProgrammation d'automates Allen-Bradley, SCADA, électricité, pneumatique": {"PLC programming", "HMI / SCADA", "Industrial automation", "Electrical / electronics", "Hydraulics / pneumatics"},
        }
        for text, expected in cases.items():
            found = set(self.suggest(text)["skills"])
            self.assertLessEqual(expected, found, text)
            self.assertFalse(found & {"C#", "SQL", "Python"}, text)

    def test_cv_is_remembered(self):
        page = self.page
        self.assertFalse(page.is_visible("#forget"))
        self.read_cv("cv.docx", docx(FRENCH))
        page.reload()
        expect(page.locator("#cvTitle")).to_have_text("Your CV profile is saved")
        expect(page.locator(".match").first).to_be_visible()
        self.assertIn("6 years", page.inner_text("#cvSaved"))
        page.click("#showProfile")
        ticked = lambda kind: page.locator(f"#{kind} input:checked").evaluate_all("all => all.map(x => x.value)")
        self.assertEqual((ticked("worked"), ticked("studied")), (["Programming", "Business and systems analysis"], ["Programming", "IT support and networks"]))
        page.locator("#worked label", has_text="Programming").click()
        page.click("#profile button.main")
        page.reload()
        page.wait_for_selector(".match")
        self.assertEqual(ticked("worked"), ["Business and systems analysis"])
        page.click("#forget")
        page.reload()
        expect(page.locator("#cvTitle")).to_have_text("Match jobs with your CV")
        page.wait_for_selector(".job")
        self.assertEqual(page.locator(".match").count(), 0)

    def test_light_and_dark(self):
        page, theme = self.page, lambda: self.page.evaluate("document.documentElement.dataset.theme")
        for device in ("light", "dark"):
            page.emulate_media(color_scheme=device)
            expect(page.locator("html")).to_have_attribute("data-theme", device)
        page.click("#theme")
        self.assertEqual((theme(), page.inner_text("#theme")), ("light", "Dark mode"))
        page.reload()
        self.assertEqual(theme(), "light")

    def test_cv_files_stay_in_the_browser(self):
        self.assertIn("6 years", self.read_cv("cv.docx", docx(FRENCH)))
        printer = self.context.new_page()
        printer.set_content(f"<pre>{FRENCH}</pre>")
        self.assertIn("6 years", self.read_cv("cv.pdf", printer.pdf()))
        self.assertIn("could not be read", self.read_cv("bad.pdf", b"%PDF-1.4 junk"))
        self.assertIn("could not be read", self.read_cv("bad.docx", b"PK junk"))
        self.assertIn("Use a PDF", self.read_cv("cv.exe", b"hello"))
        for request in self.requests:
            self.assertTrue(request.url.startswith((self.url, "data:", "blob:")), request.url)
            self.assertEqual((request.method, request.post_data), ("GET", None))
        self.assertNotIn("Tremblay", self.page.evaluate("JSON.stringify(localStorage)"))
        blocked = self.page.evaluate("fetch('https://example.com/').then(() => false, () => true)")
        self.assertTrue(blocked)

    def test_any_town(self):
        page = self.page
        near = lambda: {line.split(" · ")[1] for line in page.locator(".job .facts").all_inner_texts()}
        page.select_option("#work", "near")
        for typed, town in {"Montréal": "Montréal", "Gatineau": "Gatineau", "rouyn noranda": "Rouyn-Noranda"}.items():
            page.fill("#town", typed)
            page.locator("#q").click()
            expect(page.locator("#town")).to_have_value(town)
            page.select_option("#area", "25")
            self.assertIn(town, near())
            self.assertNotIn("Québec", near())
        self.assertIn("Rouyn-Noranda", page.locator("#elsewhere a").first.get_attribute("href"))
        page.reload()
        page.wait_for_selector(".job")
        self.assertEqual(page.input_value("#town"), "Rouyn-Noranda")
        page.fill("#town", "Atlantis")
        page.locator("#q").click()
        expect(page.locator("#town:invalid")).to_have_count(1)
        page.fill("#town", "")
        expect(page.locator("#area")).to_be_disabled()

    def test_town_from_cv(self):
        find = lambda text: self.page.evaluate("async t => { const m = await import('./places.js'); return m.townInCv(await m.loadPlaces(), t)?.name; }", text)
        for text, town in {"Alex\nGatineau, Québec J8X 1A1": "Gatineau", "12 rue Un, Val-d'Or (Québec)": "Val-d'Or", "Sherbrooke QC": "Sherbrooke",
                           "Université Laval, Québec": None, "Acme Inc., Québec": None}.items():
            self.assertEqual(find(text), town, text)
        self.assertIn("town: Gatineau", self.read_cv("cv.docx", docx("Gatineau, Québec\n" + FRENCH)))
        self.assertEqual(self.page.input_value("#town"), "Gatineau")
        self.page.click("#forget")
        self.assertEqual(self.page.input_value("#town"), "")

    def test_new_and_attractive_jobs(self):
        page, day = self.page, lambda ago: (date.today() - timedelta(days=ago)).isoformat()
        job = {**JOB, "employer": "Acme", "city": "Lévis", "place": "Lévis", "at": [46.758, -71.24], "field": "Programming", "expires": None, "url": "https://example.com/",
               "described": True, "copies": 1, "source": "", "pay_low": 60000, "pay_high": 70000, "pay_guess": False, "rate": None, "hours": None, "versus": 0}
        jobs = [{**job, "id": id, "title": title, "posted": day(ago), **more} for id, (title, ago, more) in enumerate([
            ("Fresh", 1, {"versus": 25}), ("Old", 9, {"versus": 25}), ("Underpaid", 1, {"versus": -30, "work": "Hybrid"}), ("Ordinary", 1, {}),
            ("Nurse", 1, {"versus": 25, "field": "Health care", "skills": {"Nursing": 1, "Medication": 1}}),
            ("Part time", 1, {"work": "Hybrid", "rate": [21, 21], "hours": [30, 30], "pay_low": 32760, "pay_high": 32760}),
            ("No pay", 1, {"work": "Hybrid", "pay_guess": True})])]
        rules = page.evaluate("async () => (await (await fetch('data/jobs.json')).json()).rules")
        page.route("**/data/jobs.json", lambda route: route.fulfill(json={"updated": day(0), "hidden": 0, "rules": rules, "jobs": jobs}))
        page.reload()
        page.wait_for_selector(".job")
        picks = lambda: set(page.locator(".pick-job h3").all_inner_texts())
        self.assertFalse(page.is_visible("#picksBox"))
        text = page.inner_text("#list")
        for expected in ("25% more than usual", "About $32,760 a year · $21 an hour, 30 hours a week", "Estimated $60,000 to $70,000 a year"):
            self.assertIn(expected, text)
        self.read_cv("cv.docx", docx(FRENCH))
        self.assertIn("Fresh", picks())
        self.assertIn("Pays 25% more than usual", page.inner_text("#picks"))
        self.assertFalse(picks() & {"Nurse", "Old", "Underpaid"})

    def test_page(self):
        page, count = self.page, lambda: int(self.page.inner_text("#count").split()[0])
        self.assertEqual(page.locator(".match").count(), 0)
        page.click("#sample")
        page.wait_for_selector(".match")
        everything = count()
        if page.is_visible("#moreFields"):
            page.click("#moreFields")
        self.assertEqual(sum(int(line.split(" of ")[1].split()[0]) for line in page.locator(".field .n").all_inner_texts()), everything)
        self.assertTrue(page.is_disabled("#area"))
        page.fill("#town", "sherbrooke")
        page.locator("#q").click()
        expect(page.locator("#town")).to_have_value("Sherbrooke")
        for km in (25, 100):
            page.select_option("#area", str(km))
            page.select_option("#work", "near")
            shown = [int(text) for line in page.locator(".job .facts").all_inner_texts() for text in re.findall(r" · (\d+) km · ", line)]
            self.assertTrue(shown and max(shown) <= km, shown)
        page.select_option("#area", "all"), page.select_option("#work", "any")
        links = page.locator("#elsewhere a")
        self.assertTrue(all(link.startswith("https://") for link in links.evaluate_all("all => all.map(a => a.href)")))
        page.fill("#q", "c# & sql")
        self.assertIn("q=c%23+%26+sql", links.first.get_attribute("href"))
        page.fill("#q", "")
        self.assertEqual(page.locator(".field.best").count(), 1)
        page.locator(".field").first.click()
        self.assertLess(count(), everything)
        page.locator(".field[aria-pressed=true]").click()
        page.fill("#match", "60")
        self.assertTrue(all(int(text[:-1]) >= 60 for text in page.locator(".match b").all_inner_texts()))
        page.fill("#match", "0")
        page.locator(".job select").first.select_option("applied")
        page.locator(".job summary").first.click()
        page.locator(".job textarea").first.fill("Called <b>HR</b>")
        page.locator("#q").click()
        page.reload()
        page.wait_for_selector(".match")
        page.select_option("#mine", "applied")
        self.assertEqual(count(), 1)
        self.assertEqual(page.locator(".job textarea").input_value(), "Called <b>HR</b>")
        page.set_viewport_size({"width": 360, "height": 800})
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
