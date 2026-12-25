"""Pure definitions for P62 HR Attrition & Workforce Analytics (SAMPLE).

Every threshold/assumption that decides a headline lives here so the
pipeline, workbook, report and docs all state the same numbers.
The flight-risk score is a transparent rule-based heuristic — it is
NOT a fitted ML model and must never be sold as a prediction.
"""
from datetime import date

AS_OF = date(2025, 12, 31)
PERIOD_START = date(2023, 1, 1)
HEADLINE_YEAR = 2025

DEPARTMENTS = ["Engineering", "Product", "Sales", "Customer Support",
               "Operations", "Finance", "People & Culture", "Marketing"]
CHANNELS = ["Referral", "LinkedIn", "Job board", "Agency", "Direct"]
STAGES = ["Applied", "Screen", "Interview", "Offer", "Joined"]

# Monthly salary bands (PKR) by level; midpoint drives compa-ratio.
SALARY_BANDS = {  # level: (min, max)
    "L1": (80000, 120000), "L2": (120000, 180000),
    "L3": (180000, 270000), "L4": (270000, 400000),
    "L5": (400000, 600000), "L6": (600000, 900000),
}
# Replacement-cost assumption: share of one year of salary, by level.
# Covers recruiting, onboarding/ramp and lost productivity. Stated
# planning assumption, not a measured cost (see docs/method.md).
REPLACEMENT_FACTOR = {"L1": 0.50, "L2": 0.50, "L3": 0.75,
                      "L4": 0.75, "L5": 1.00, "L6": 1.50}

TENURE_BANDS = ["<1 year", "1-2 years", "2-4 years", "4-6 years", "6+ years"]


def tenure_band(years):
    if years < 1:
        return "<1 year"
    if years < 2:
        return "1-2 years"
    if years < 4:
        return "2-4 years"
    if years < 6:
        return "4-6 years"
    return "6+ years"


def attrition_rate_pct(leavers, start_hc, end_hc):
    """Leavers / average headcount ((start+end)/2), in percent.

    Zero/empty population returns 0.0 rather than dividing by zero —
    an empty department has no attrition rate, and 0.0 with the
    headcounts printed alongside is the honest display value.
    """
    avg = (start_hc + end_hc) / 2
    if avg <= 0:
        return 0.0
    return round(100.0 * leavers / avg, 2)


def compa_ratio(level, monthly_salary_pkr):
    lo, hi = SALARY_BANDS[level]
    return monthly_salary_pkr / ((lo + hi) / 2)


def replacement_cost_pkr(level, monthly_salary_pkr):
    """Assumption-based cost of replacing one leaver (PKR, rounded)."""
    return int(round(REPLACEMENT_FACTOR[level] * 12 * monthly_salary_pkr))


def risk_score(tenure_years, overtime_hours, promotion_lag_months,
               commute_km, performance_rating, compa, manager_attrition_pct):
    """Transparent flight-risk points (active employees only).

    Returns (score, [reason strings]). Max 15 points. Heuristic
    triage for retention conversations, not a probability.
    """
    score, reasons = 0, []
    if tenure_years < 0.5:
        score += 1; reasons.append("tenure <6m (+1)")
    elif tenure_years < 2:
        score += 2; reasons.append("tenure 6m-2y (+2)")
    elif tenure_years < 4:
        score += 1; reasons.append("tenure 2-4y (+1)")
    if overtime_hours >= 15:
        score += 2; reasons.append("overtime >=15h/mo (+2)")
    elif overtime_hours >= 10:
        score += 1; reasons.append("overtime 10-14h/mo (+1)")
    if promotion_lag_months >= 30:
        score += 2; reasons.append("no promotion 30m+ (+2)")
    elif promotion_lag_months >= 18:
        score += 1; reasons.append("no promotion 18-29m (+1)")
    if commute_km >= 30:
        score += 2; reasons.append("commute >=30km (+2)")
    elif commute_km >= 20:
        score += 1; reasons.append("commute 20-29km (+1)")
    if performance_rating >= 4 and promotion_lag_months >= 18:
        score += 2; reasons.append("high performer, promotion lag (+2)")
    if performance_rating <= 2:
        score += 1; reasons.append("low performance rating (+1)")
    if compa < 0.90:
        score += 2; reasons.append("pay below 90% of band midpoint (+2)")
    elif compa < 0.97:
        score += 1; reasons.append("pay 90-97% of band midpoint (+1)")
    if manager_attrition_pct >= 25:
        score += 2; reasons.append("manager team attrition >=25% (+2)")
    elif manager_attrition_pct >= 15:
        score += 1; reasons.append("manager team attrition 15-24% (+1)")
    return score, reasons


def risk_band(score):
    if score >= 8:
        return "Critical"
    if score >= 6:
        return "High"
    if score >= 3:
        return "Medium"
    return "Low"


RISK_BANDS = ["Low", "Medium", "High", "Critical"]


def conversion_pct(numerator, denominator):
    """Funnel conversion in percent; 0.0 on an empty stage."""
    if denominator <= 0:
        return 0.0
    return round(100.0 * numerator / denominator, 2)


def km_curve(durations_months, exited, max_month=36):
    """Kaplan-Meier survival by whole month of tenure.

    durations_months: whole months of tenure at exit or censoring
    (as-of), per person — someone leaving at 5.5 months has duration 5:
    they survived 5 full months, not 6. exited: True if they left.
    Returns month/at_risk/exits/survival_pct for months 0..max_month,
    where survival_pct is the KM estimate of still being employed
    after that many completed months, exits counts departures during
    the month ending at that point, and at_risk is the risk set at
    the start of that month (standard KM; censored people leave the
    risk set after their censoring month).
    """
    rows, survival = [], 1.0
    for m in range(0, max_month + 1):
        if m == 0:
            at_risk, exits = len(durations_months), 0
        else:
            at_risk = sum(1 for d in durations_months if d >= m - 1)
            exits = sum(1 for d, e in zip(durations_months, exited)
                        if e and d == m - 1)
            if at_risk > 0:
                survival *= (1 - exits / at_risk)
        rows.append({"month": m, "at_risk": at_risk, "exits": exits,
                     "survival_pct": round(100.0 * survival, 2)})
    return rows
