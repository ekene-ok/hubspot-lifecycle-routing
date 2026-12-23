# HubSpot Lifecycle and Lead Routing: How Do We Make Sure No Lead Goes Unanswered?

**In one line:** with new rules, every qualified lead gets an owner and 78% hear back within a day (up from 30%). That could mean about 19% more customers.

This picks up where my [CRM data hygiene audit](https://github.com/ekene-ok/crm-data-hygiene-audit) left off. Ferncast is a made-up video and podcast recording app, and the audit found a lot of leads that nobody in sales owned. Here I work on the fix: which leads go to sales, who gets each one, and what happens if nobody follows up. I tested the rules on six months of made-up leads.

## What I found

- **Sales was getting too many leads, too slowly.** Almost every form fill counted as ready for sales. 39% were never given to anyone, and only 30% heard back within a day
- **A simple points score tells you who's buying and who's browsing.** 8% to 17% of contacts with 40 points or more became customers, compared to 1% to 3% below that
- **The new rules cut the leads sales handles in half** (from about 1,270 to 610 a month). Every one of them has an owner, and 78% hear back within a day
- **More of those leads buy.** 12% become customers, up from 5%. Across all leads, that's about 19% more customers in six months

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/01_before_after_dark.png">
  <img alt="Every lead now gets an owner, and most hear back within a day" src="images/01_before_after.png">
</picture>

**How to read it:** grey is the old process and teal is the new rules, tested on the same leads.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/02_score_bands_dark.png">
  <img alt="Contacts scoring 40 or more are far more likely to buy" src="images/02_score_bands.png">
</picture>

**How to read it:** the teal bars (scores of 40 and up) are the leads that now go to sales.

## What I'd do

1. Turn on the score and the routing rules, with an alert if nobody has followed up in 24 hours
2. Send helpful emails to anyone under 40 points instead of passing them to sales, so they can come back when they're ready
3. Check which leads bought after 60 days, and adjust the points from there

## Why it matters

That's about 177 more customers a year, worth roughly $0.6M to $1.3M in first-year revenue (assuming each one pays $3,600 to $7,200). Each salesperson also goes from about 42 new leads a week to 20.

## Words used here

- **MQL (marketing qualified lead):** a lead marketing hands to sales as ready for a conversation
- **Lead score:** points for how well a contact fits (company size, role) and how interested they seem (pricing page visits, product use)
- **Routing:** the rules that decide which salesperson gets each lead

<details>
<summary><b>The full analysis: method, detail and how to run it</b> (for technical readers)</summary>

## What's in the repo

| Path | What it is |
|---|---|
| [config/scoring.yaml](config/scoring.yaml) | Fit and engagement points, the MQL threshold (40) and the demo-request fast track |
| [config/routing.yaml](config/routing.yaml) | Routing rules in order, teams, capacity limit (40 open MQLs per rep), SLA timers, product-qualified account rules |
| [config/lifecycle.yaml](config/lifecycle.yaml) | Lifecycle stage definitions and the recycle rule |
| [config/properties.json](config/properties.json) | The custom HubSpot properties the rules need |
| [src/rules.py](src/rules.py) | A rule engine that reads the config: scoring, working-hours routing with round robin and capacity, first-touch timing |
| [src/hubspot_setup.py](src/hubspot_setup.py) | Creates the custom properties in a HubSpot account through the CRM properties API (dry run by default) |
| [docs/workflows.md](docs/workflows.md) | How to build the four workflows in HubSpot's workflow editor, with plan requirements |
| [src/generate_data.py](src/generate_data.py) | Six months of made-up contacts (9,000) and how the old process handled them |
| [sql/](sql/) | DuckDB queries for the old process, conversion by response speed and conversion by score band |
| [src/run_analysis.py](src/run_analysis.py) | Scores every contact, simulates the new routing on the same leads, writes [results/](results/) |
| [tests/test_rules.py](tests/test_rules.py) | Eight checks that the rules behave as the config says |

## Method

1. **Old process.** Every form fill except the newsletter became an MQL. The data records who was assigned and how many hours passed before the first call, email or meeting ([results/old_process.csv](results/old_process.csv)): 7,642 MQLs in six months, 39.2% never assigned, 30.0% contacted within 24 hours, and 40.5% from students or companies of 1 to 10 people
2. **Score check.** The new score ranks contacts well: the top 20% by score hold 48% of the customers ([results/score_check.csv](results/score_check.csv)). The threshold of 40 keeps 76% of eventual customers in the MQL group while cutting MQL volume by 52%. The other 24% go to nurture emails and can still buy on their own
3. **New process, simulated.** The same leads run through [src/rules.py](src/rules.py): owners assigned at the next local working hour, round robin within each team, reps skipped when they hold 40 MQLs from the last 7 days, and first touch drawn from a realistic response pattern with a 24-hour alert
4. **Outcome.** Each contact's chance of buying comes from the formula that generated the data, using the new response times. Comparing expected customers (rather than one random draw) removes noise from the before and after comparison

| Measure | Old process | New rules |
|---|---|---|
| MQLs per month | 1,274 | 610 |
| MQLs with an owner | 60.8% | 100% |
| MQLs contacted within 24 hours | 30.0% | 77.5% |
| MQLs contacted within 1 hour | 1.4% | 19.4% |
| MQLs per rep per week | 42.5 | 20.3 |
| Customer rate among MQLs | 5.4% | 12.3% |
| Expected customers in six months | 456 | 545 |

Source: [results/before_after.csv](results/before_after.csv). Value: [results/value.csv](results/value.csv).

## What would change the answer

- **The speed effect is an assumption.** The made-up data assumes leads contacted within an hour are more likely to buy. Most of the gain in customers depends on it. A real team should measure its own effect, for example by comparing conversion for leads that arrive just before and just after working hours
- **Capacity.** If reps can't handle 20 MQLs a week, raise the threshold; the score bands show what that would cost in missed customers
- **First-year value per customer** ($3,600 to $7,200) is a planning assumption, not a measured figure

## Run it

```bash
pip install -r requirements.txt
python src/generate_data.py      # data/contacts.csv
python src/run_analysis.py       # results/
python src/make_charts.py        # images/
python -m pytest tests           # rule checks
python src/hubspot_setup.py      # dry run of the HubSpot property setup
```

To create the properties in HubSpot, make a free developer test account, add a private app with the `crm.schemas.contacts.write` and `crm.schemas.companies.write` scopes, set `HUBSPOT_TOKEN` and run `python src/hubspot_setup.py --apply`. Then build the workflows from [docs/workflows.md](docs/workflows.md).

## Tools

Python (pandas, numpy, PyYAML), DuckDB SQL, matplotlib, the HubSpot CRM properties API, pytest. All data is made up; no real HubSpot account or customer data is used.

</details>
