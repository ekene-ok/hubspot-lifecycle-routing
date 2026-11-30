"""Charts for the README, from results/."""
from pathlib import Path
import sys
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brand_style as b

ROOT = Path(__file__).resolve().parents[1]
RES, IMG = ROOT / "results", ROOT / "images"
COLOR = b.PROJECT["hubspot-lifecycle-routing"]
pct = lambda v: f"{v:.0%}"


def main():
    IMG.mkdir(exist_ok=True)
    ba = pd.read_csv(RES / "before_after.csv").set_index("measure")
    rows = ["MQLs with an owner", "MQLs contacted within 24 hours", "Customer rate among MQLs"]
    labels = ["Have an owner", "Contacted within a day", "Become customers"]
    fig, ax = b.chart(height=3.6, label_in=2.0)
    b.titles(fig, "Every lead now gets an owner, and most hear back within a day",
             "Share of marketing qualified leads (MQLs), old process against the new rules, same six months of leads")
    b.paired_hbar(ax, labels, [ba.loc[r, "old"] for r in rows], [ba.loc[r, "new"] for r in rows], {0, 1, 2}, pct, COLOR,
                  names=("Old process", "New rules"))
    b.credit(fig, "made-up Ferncast data; the new rules are simulated on the same leads")
    _o, _n = ba.loc[rows[1], "old"], ba.loc[rows[1], "new"]
    b.note_after(ax, pct(_n), f"{float(pct(_n)[:-1]) / float(pct(_o)[:-1]):.1f} times the old rate")
    b.save(fig, IMG / "01_before_after.png")

    sb = pd.read_csv(RES / "score_bands.csv")
    labs = [s.split(" ", 1)[1] for s in sb["score_band"]]
    fig, ax = b.chart(height=3.8, label_in=0.2, xaxis="ticks")
    b.titles(fig, "Contacts scoring 40 or more are far more likely to buy",
             "Share of contacts who became customers within 90 days, by new lead score")
    b.vbar(ax, labs, list(sb["customer_rate"]), {i for i, s in enumerate(sb["score_band"]) if not s.startswith(("1", "2"))},
           lambda v: f"{v:.1%}", COLOR)
    b.credit(fig, "made-up Ferncast data, 9,000 contacts. Scores of 40 and up become MQLs")
    b.save(fig, IMG / "02_score_bands.png")


if __name__ == "__main__":
    main()
