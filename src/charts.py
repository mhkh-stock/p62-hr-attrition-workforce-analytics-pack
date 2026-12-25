"""Charts (P62 SAMPLE). All titles carry SAMPLE."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
plt.rcParams.update({"figure.dpi": 130, "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False})


def _save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name)
    plt.close(fig)
    return name


def build():
    s = json.loads((OUT / "hr_summary_SAMPLE.json").read_text())
    names = []
    dept = pd.read_csv(OUT / "attrition_by_department_SAMPLE.csv")
    dept = dept.sort_values("attrition_rate_pct")
    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    ax.barh(dept["department"], dept["attrition_rate_pct"],
            color=["#c0392b" if v >= 25 else "#e0b341" if v >= 15
                   else "#2e7d5b" for v in dept["attrition_rate_pct"]])
    ax.axvline(s["attrition_2025_pct"], color="#1f3864", ls="--",
               label=f"Company {s['attrition_2025_pct']:.2f}%")
    for y, v, n in zip(dept["department"], dept["attrition_rate_pct"],
                       dept["leavers"]):
        ax.text(v + 0.6, y, f"{v:.1f}% ({n} leavers)", va="center",
                fontsize=9)
    ax.set_xlim(0, dept["attrition_rate_pct"].max() * 1.32)
    ax.set_xlabel("2025 attrition % (leavers / average headcount)")
    ax.set_title("Attrition by department, 2025 (SAMPLE)")
    ax.legend(frameon=False)
    names.append(_save(fig, "attrition_by_department_SAMPLE.png"))

    monthly = pd.read_csv(OUT / "monthly_headcount_SAMPLE.csv")
    fig, ax = plt.subplots(figsize=(8.4, 4.2))
    x = range(len(monthly))
    ax.bar([i - 0.2 for i in x], monthly["joiners"], 0.4,
           label="Joiners", color="#2e7d5b")
    ax.bar([i + 0.2 for i in x], monthly["leavers"], 0.4,
           label="Leavers", color="#c0392b")
    ax2 = ax.twinx()
    ax2.plot(x, monthly["end_hc"], color="#1f3864", lw=2,
             label="Headcount (month end)")
    ax2.set_ylabel("Headcount")
    ax2.spines["top"].set_visible(False)
    ax.set_xticks(list(x)[::3],
                  [m[2:] for m in monthly["month"]][::3], rotation=45)
    ax.set_ylabel("People per month")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, frameon=False, fontsize=9)
    ax.set_title("Monthly joiners, leavers and headcount 2023-2025 (SAMPLE)")
    names.append(_save(fig, "monthly_headcount_SAMPLE.png"))

    funnel = pd.read_csv(OUT / "hiring_funnel_SAMPLE.csv")
    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    ax.barh(funnel["stage"][::-1], funnel["applications_reaching"][::-1],
            color=["#2e7d5b", "#5b8c5a", "#e0b341", "#e07b39",
                   "#31597f"][::-1])
    for y, v, p in zip(funnel["stage"][::-1],
                       funnel["applications_reaching"][::-1],
                       funnel["conversion_from_applied_pct"][::-1]):
        ax.text(v * 1.03, y, f"{v:,} ({p:.2f}% of applied)",
                va="center", fontsize=9)
    ax.set_xlim(0, funnel["applications_reaching"].max() * 1.38)
    ax.set_xlabel("Applications reaching stage, 2023-2025")
    ax.set_title("Hiring funnel — applied to joined (SAMPLE)")
    names.append(_save(fig, "hiring_funnel_SAMPLE.png"))

    km = pd.read_csv(OUT / "retention_curve_SAMPLE.csv")
    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    ax.step(km["month"], km["survival_pct"], where="post",
            color="#1f3864", lw=2)
    ax.fill_between(km["month"], km["survival_pct"], step="post",
                    color="#1f3864", alpha=0.12)
    for m in (6, 12, 24, 36):
        v = float(km.loc[km["month"] == m, "survival_pct"].iloc[0])
        ax.plot([m], [v], "o", color="#c0392b")
        ax.annotate(f"{m}m: {v:.1f}%", (m, v), textcoords="offset points",
                    xytext=(4, 6), fontsize=9)
    ax.set_xlabel("Months since hire (hires from Jan 2023 only)")
    ax.set_ylabel("Still employed % (Kaplan-Meier)")
    ax.set_ylim(55, 102)
    ax.set_title("Retention curve by tenure (SAMPLE)")
    names.append(_save(fig, "retention_curve_SAMPLE.png"))
    return names


if __name__ == "__main__":
    print(build())
