"""Turns alerts into analysis cases with deadlines, priority and (simulated) analyst outcomes.

Two flows:
- COE: cash operation >= R$ 50k -> objective report to Coaf by the next business day.
- COS: suspicious-activity analysis -> concluded within 45 days of selection; if the decision is
  to report, the Coaf communication is due by the next business day after the decision.
"""
import random

import numpy as np
import pandas as pd
from pandas.tseries.offsets import BDay

from src.config import ANALYSIS_DEADLINE_DAYS, RULE_WEIGHTS

RISK_POINTS = {"HIGH": 20, "MEDIUM": 10, "LOW": 0, "PROHIBITED": 30}


def build_cases(alerts: pd.DataFrame, entities: pd.DataFrame, decisions: pd.DataFrame) -> pd.DataFrame:
    info = entities.merge(decisions[["entity_id", "risk_rating"]], on="entity_id").set_index("entity_id")
    a = alerts.copy()
    a["flow"] = np.where(a.rule == "R01_CASH_50K", "COE", "COS")
    a["month"] = a.selected_on.dt.to_period("M")
    rows = []
    for (eid, flow, month), g in a.groupby(["entity_id", "flow", "month"]):
        groups = [g.iloc[[i]] for i in range(len(g))] if flow == "COE" else [g]
        for grp in groups:
            selected = grp.selected_on.min()
            if flow == "COE":
                due = grp.event_date.min() + BDay(1)
            else:
                due = selected + pd.Timedelta(days=ANALYSIS_DEADLINE_DAYS)
            rating = info.at[eid, "risk_rating"]
            total = grp.amount.sum()
            priority = (sum(RULE_WEIGHTS[r] for r in grp.rule.unique()) + RISK_POINTS.get(rating, 0)
                        + min(20, int(total // 50_000)))
            rows.append({
                "entity_id": eid,
                "legal_name": info.at[eid, "legal_name"],
                "segment": info.at[eid, "segment"],
                "risk_rating": rating,
                "flow": flow,
                "rules": ", ".join(sorted(grp.rule.unique())),
                "alert_ids": ", ".join(grp.alert_id),
                "n_alerts": len(grp),
                "total_amount": round(total, 2),
                "selected_on": selected,
                "due_date": due,
                "priority_score": priority,
            })
    cases = pd.DataFrame(rows).sort_values(["selected_on", "entity_id"]).reset_index(drop=True)
    cases.insert(0, "case_id", [f"CS{i + 1:04d}" for i in range(len(cases))])
    return cases


def simulate_analyst_reviews(cases: pd.DataFrame, as_of, seed: int = 7) -> pd.DataFrame:
    """DEMO ONLY: simulates analyst outcomes so the KPIs have history to measure."""
    rng = random.Random(seed)
    as_of = pd.Timestamp(as_of)
    out = cases.copy()
    status, concluded, communicated = [], [], []
    for c in out.itertuples():
        if c.flow == "COE":
            sent = c.due_date if rng.random() < 0.9 else c.due_date + BDay(1)
            status.append("COMMUNICATED"); concluded.append(c.selected_on); communicated.append(sent)
            continue
        days_needed = rng.randint(4, 52)
        end = c.selected_on + pd.Timedelta(days=days_needed)
        if end > as_of:
            status.append("OPEN"); concluded.append(pd.NaT); communicated.append(pd.NaT)
            continue
        p_report = 0.2
        if "R02" in c.rules or "R03" in c.rules:
            p_report += 0.3
        if "R05" in c.rules:
            p_report += 0.2
        if c.risk_rating == "HIGH":
            p_report += 0.15
        if rng.random() < p_report:
            lag = 1 if rng.random() < 0.92 else 3
            status.append("COMMUNICATED"); concluded.append(end); communicated.append(end + BDay(lag))
        else:
            status.append("CLOSED_NO_SUSPICION"); concluded.append(end); communicated.append(pd.NaT)
    out["status"] = status
    out["concluded_on"] = pd.to_datetime(concluded)
    out["communicated_on"] = pd.to_datetime(communicated)

    out["analysis_days"] = (out.concluded_on - out.selected_on).dt.days
    within = np.where(out.flow == "COS", out.concluded_on <= out.due_date, out.communicated_on <= out.due_date)
    out["within_analysis_deadline"] = np.where(out.status == "OPEN", np.nan, within.astype(float))
    base = np.where(out.flow == "COE", out.selected_on - pd.Timedelta(days=1), out.concluded_on)
    out["communication_bdays"] = [
        int(np.busday_count(pd.Timestamp(b).date(), pd.Timestamp(s).date())) if pd.notna(s) else np.nan
        for b, s in zip(base, out.communicated_on)
    ]
    out["days_open"] = np.where(out.status == "OPEN", (as_of - out.selected_on).dt.days, np.nan)
    out["days_to_deadline"] = np.where(out.status == "OPEN", (out.due_date - as_of).dt.days, np.nan)
    return out


def open_queue(cases: pd.DataFrame) -> pd.DataFrame:
    q = cases[cases.status == "OPEN"].copy()
    return q.sort_values(["days_to_deadline", "priority_score"], ascending=[True, False])
