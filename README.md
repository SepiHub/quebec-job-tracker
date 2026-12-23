# Quebec Job Tracker

**[Open the live site](https://sepihub.github.io/quebec-job-tracker/)**

Current jobs in Quebec, matched with your CV, plus a cleaned database of a full year
of tech postings. It covers IT and programming, accounting, office work, health care,
education, social services, engineering and industrial automation.

## The job board

- **Reads your CV in the browser.** PDF, Word or text. The file is never uploaded
  or saved, and a security policy stops the page from contacting any other site.
- **Ranks fields** (programming, data, IT support and so on) by how many of their
  jobs match you, and shows the skills each one often asks for that you don't list.
- **Picks out new, attractive jobs:** posted this week, with a good match, better pay than
  usual or work from home.
- **Shows yearly pay** from the ad's hourly rate and weekly hours, and compares it with a year
  of Quebec ads for the same occupation. Ads without pay get an estimate, marked as one.
- **Works from any town in Quebec.** Pick yours, or let it read the town from your CV, and
  distances are measured from there.
- **Filters** by date posted, match %, odds, distance and remote work.
- **Searches other sites** for the same field: Indeed, Québec emploi, Jobillico and Desjardins.
- **Tracks applications** with a status and notes, kept only in your browser.
- **Updates itself** every day with GitHub Actions.

**Match %** weighs skills (75), past jobs and studies in the same field (25),
experience (15), education (10) and each required language (5), counting only what
the ad mentions and the CV shows. A related skill counts half, and
so does one listed as an asset. **Odds** start from the match and drop for gaps such
as missing years, education, language or a required licence, like a nurse's. They are a rule of thumb, not a probability.

## A year of postings

Quebec's postings on Job Bank from December 2025 to November 2026 include 5,038 in
analyst, IT and programming occupations. Most are not separate jobs:

| Label | Postings | Meaning |
|---|---|---|
| Mass-posted | 2,789 | Same title in 20 or more towns in one month |
| Re-listed | 314 | Same job posted again in the same town within 60 days |
| Copy | 84 | Same title and pay in a few towns; one is kept |
| **Unique** | **1,851** | Used for the analysis |

In November alone, 11 ad titles copied across the province made up 2,697 of the
2,904 postings. Counting raw postings would have shown a hiring boom that didn't exist.

Median pay of the unique jobs, all experience levels:

| Type | Quebec City and Lévis | Rest of Quebec |
|---|---|---|
| Analyst | $81,600 (87 jobs) | $83,000 (756) |
| Programming | $84,200 (41) | $92,500 (439) |
| IT | $67,900 (53) | $67,500 (335) |

The filter is written in SQL with window functions: [sql/flags.sql](sql/flags.sql).

## Run it

Python 3.10+, nothing else to install.

    python download.py                    # a year of monthly files, about 550 MB
    python build.py                       # creates data/jobs.db
    python board/collect.py               # reads current jobs, slowly on purpose
    python board/export.py                # writes docs/data/jobs.json
    python -m http.server -d docs         # opens the site at localhost:8000
    python -m unittest discover tests     # website tests also need playwright

`collect.py` requests one page every 5 seconds, as Job Bank's robots.txt asks, and
reads each ad once. The first run can take a few hours.

## Limits

- Usual pay covers occupations with at least 30 ads, and doesn't separate junior from
  senior jobs. `board/typical_pay.py` works it out.
- Distances are in a straight line, from town centre to town centre.
- Skills are found by searching the ad's text, so some are missed.
- Job Bank doesn't carry every job, and its categories are sometimes wrong.
- The monthly files have no employer names, so two companies using the same title,
  town and pay can be mistaken for one job.
- Pay is converted to yearly at 37.5 hours a week. Obvious unit mix-ups are
  corrected, and figures outside $30,000 to $300,000 are left out.

## Sources

- [Job Postings Advertised on Canada's National Job Bank Website](https://open.canada.ca/data/en/dataset/ea639e28-c0fc-48bf-b5dd-b8899bd43072).
  Contains information licensed under the Open Government Licence – Canada.
- Current jobs: facts and links from [Job Bank](https://www.jobbank.gc.ca/jobsearch/)
  (Employment and Social Development Canada) and its partner sites. This is an
  unofficial copy. The ads' text is not republished.
- Town locations: [Canadian Geographical Names Service](https://geonames.nrcan.gc.ca/)
  (Natural Resources Canada), Open Government Licence – Canada.
- PDF reading: [PDF.js](https://mozilla.github.io/pdf.js/) by Mozilla, Apache 2.0.
