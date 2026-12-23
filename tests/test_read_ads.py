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

    def test_area(self):
        self.assertEqual(s.area(job(city="Lévis")), "Local")
        self.assertEqual(s.area(job(city="Brossard", source_title="Analyste - Ville de Québec")), "Local")
        self.assertEqual(s.area(job(city="Montréal", workplace="Remote")), "Remote in Quebec")
        self.assertEqual(s.area(job(city="Montréal")), "Elsewhere in Quebec")


class Fields(unittest.TestCase):
    def test_title_beats_category(self):
        cases = {"Analyste-programmeur .Net (Sr.)": "Programming", "Analyste en sécurité réseau": "Cybersecurity",
                 "Conseiller en valorisation des données": "Data and databases", "Analyste d'affaires": "Business and systems analysis",
                 "Technicien informatique": "IT support and networks", "Application solution architect": "Architecture and cloud",
                 "Analyste financier": "Finance analysis"}
        for title, field in cases.items():
            self.assertEqual(s.field_of(job(source_title=title, noc="21222")), field, title)

    def test_category_is_the_fallback(self):
        self.assertEqual(s.field_of({"title": "Spécialiste", "noc": "21211"}), "Data and databases")


if __name__ == "__main__":
    unittest.main()
