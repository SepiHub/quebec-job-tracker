import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "board"))
import read_ads as s


def job(description="", **extra):
    return {"title": "programmer analyst", "source_title": None, "city": "Québec", "description": description, **extra}


class Reading(unittest.TestCase):
    def test_years(self):
        cases = {"Minimum dix (10) années d'expérience en TI": 10, "3 à 5 ans d'expérience": 3,
                 "deux années d'expérience pertinente": 2, "At least 4+ years of experience": 4,
                 "Entreprise fondée depuis 30 ans": None, "contrat de 2 ans": None}
        for text, expected in cases.items():
            self.assertEqual(s.years_needed(job(text)), expected, text)
        self.assertEqual(s.years_needed(job(experience="2 years to less than 3 years")), 2)
        self.assertEqual(s.years_needed(job(experience="7 months to less than 1 year")), 0)

    def test_education_takes_the_lowest_accepted(self):
        self.assertEqual(s.education_needed(job("BAC ou DEC en informatique")), 2)
        self.assertEqual(s.education_needed(job("Baccalauréat en informatique")), 3)
        self.assertEqual(s.education_needed(job("Rien de précis")), 0)

    def test_skill_names_do_not_bleed(self):
        self.assertNotIn("Java", s.skills_in("JavaScript"))
        self.assertIn("C#", s.skills_in("Développement en C#, SQL"))
        self.assertIn(".NET", s.skills_in("Analyste .NET"))
        self.assertNotIn("R", s.skills_in("R et D, service RH"))

    def test_bonus_skills_weigh_half(self):
        found = s.skills_in("SQL requis. Python est un atout.")
        self.assertEqual((found["SQL"], found["Python"]), (1, 0.5))
        found = s.skills_in("Bonne base en SQL.Atouts : Vue, GitLab.Ce que nous offrons avec Python")
        self.assertEqual((found["SQL"], found["Git"], found["Python"]), (1, 0.5, 1))
        self.assertIn(".NET", s.skills_in("Développeur ASP.NET ou .NET"))

    def test_place_and_distance(self):
        self.assertEqual(s.place_of(job(city="Brossard", source_title="Analyste - Ville de Québec")), "Québec")
        self.assertEqual(s.place_of(job(city="Montréal")), "Montréal")
        for title, town in {"Analyste Ville de Montréal et environ": "Montréal", "Ville de Trois-Rivières Analyste": "Trois-Rivières",
                            "Ville de Nulle-Part": "Laval", "Analyst, Quebec City": "Québec"}.items():
            self.assertEqual(s.place_of(job(city="Laval", source_title=title)), town, title)
        self.assertEqual(s.analyse(job(city="MONTREAL"))["at"], s.analyse(job(city="Montréal"))["at"])
        self.assertIsNone(s.analyse(job(city="Various locations"))["at"])
        for suburb, city in {"Verdun": "Montréal", "Sainte-Foy": "Québec", "Hull": "Gatineau"}.items():
            self.assertNotEqual(s.locate(suburb), s.locate(city), suburb)

    def test_sector_skills_stay_in_their_field(self):
        text = "Gestion des dépendances npm, Scrum, Lean. Clinique dentaire comme client. Health benefits: Dental plan."
        self.assertEqual(set(s.analyse(job(text, noc="21232"))["skills"]), {"Agile / Scrum"})
        self.assertIn("Dental care", s.analyse(job("Clinique dentaire", noc="33100"))["skills"])
        self.assertIn("Lean / Six Sigma", s.analyse(job("Amélioration Lean", noc="22302"))["skills"])
        self.assertTrue(all(name in s.SKILLS for name in s.SECTOR_OF))

    def test_everyday_words_are_not_tech_skills(self):
        found = s.analyse(job("Children eat and rest in a safe place", noc="42202"))["skills"]
        self.assertEqual(set(found), {"Early childhood education"})
        self.assertIn("REST APIs", s.skills_in("Services REST et SQL"))

    def test_misfiled_engineer(self):
        found = s.analyse(job("Gestion du trafic", noc="42201", source_title="Ingénieure ou ingénieur (mobilité)"))
        self.assertEqual(found["field"], "Engineering and automation")
        self.assertNotIn("Counselling and support", found["skills"])

    def test_licensed_jobs_need_the_licence(self):
        nurse = s.analyse(job("Soins aux patients", noc="31301"))
        self.assertIn(s.NURSE, nurse["skills"])
        self.assertEqual(nurse["field"], "Health care")
        self.assertNotIn(s.NURSE, s.analyse(job("Travaille avec l'infirmière clinicienne, OIIQ", noc="33102"))["skills"])
        for noc, licence in {"31301": s.NURSE, "32101": s.PRACTICAL_NURSE, "31302": s.NURSE_PRACTITIONER}.items():
            found = s.analyse(job("Équipe avec OIIQ, OIIAQ et infirmière praticienne", noc=noc))["skills"]
            self.assertEqual([name for name in found if name in s.NURSING], [licence])


class Fields(unittest.TestCase):
    def test_title_beats_category(self):
        cases = {"Analyste-programmeur .Net (Sr.)": "Programming", "Analyste en sécurité réseau": "Cybersecurity",
                 "Conseiller en valorisation des données": "Data and databases", "Analyste d'affaires": "Business and systems analysis",
                 "Technicien informatique": "IT support and networks", "Application solution architect": "Architecture and cloud",
                 "Analyste financier": "Accounting and finance"}
        for title, field in cases.items():
            self.assertEqual(s.field_of(job(source_title=title, noc="21222")), field, title)

    def test_other_occupations_go_by_code(self):
        for noc, field in {"41221": "Education and childcare", "22310": "Engineering and automation", "42201": "Social services"}.items():
            self.assertEqual(s.field_of(job(source_title="Conseiller en support", noc=noc)), field)

    def test_category_is_the_fallback(self):
        self.assertEqual(s.field_of({"title": "Spécialiste", "noc": "21211"}), "Data and databases")


if __name__ == "__main__":
    unittest.main()
