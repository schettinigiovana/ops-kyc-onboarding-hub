"""Transaction monitoring rules (inspired by BCB Carta Circular 4.001/2020 scenarios)."""
import pandas as pd

from src import config as C

INFLOW = ["WIRE_IN", "PIX_IN", "CASH_DEPOSIT"]


def _alert(entity_id, rule, event_date, amount, txn_ids, detail):
    return {"entity_id": entity_id, "rule": rule, "event_date": pd.Timestamp(event_date).normalize(),
            "amount": round(float(amount), 2), "txn_ids": txn_ids, "detail": detail}


def r01_cash(tx):
    cash = tx[tx.type.isin(["CASH_DEPOSIT", "CASH_WITHDRAWAL"]) & (tx.amount >= C.CASH_REPORTING_THRESHOLD)]
    return [_alert(r.entity_id, "R01_CASH_50K", r.date, r.amount, r.txn_id,
                   f"{r.type} >= R$ 50k: objective report to Coaf by next business day")
            for r in cash.itertuples()]


def r02_split_cash(tx):
    dep = tx[(tx.type == "CASH_DEPOSIT") & (tx.amount >= C.SPLIT_CASH_FLOOR) & (tx.amount < C.CASH_REPORTING_THRESHOLD)]
    alerts = []
    for eid, g in dep.sort_values("date").groupby("entity_id"):
        rows = list(g.itertuples())
        i = 0
        while i < len(rows):
            j = i
            while j + 1 < len(rows) and (rows[j + 1].date - rows[i].date).days <= C.SPLIT_WINDOW_DAYS:
                j += 1
            cluster = rows[i:j + 1]
            total = sum(c.amount for c in cluster)
            if len(cluster) >= 2 and total >= C.CASH_REPORTING_THRESHOLD:
                alerts.append(_alert(eid, "R02_SPLIT_CASH", cluster[-1].date, total,
                                     ";".join(c.txn_id for c in cluster),
                                     f"{len(cluster)} cash deposits just under R$ 50k within {C.SPLIT_WINDOW_DAYS} days"))
                i = j + 1
            else:
                i += 1
    return alerts


def r03_pass_through(tx):
    ins = tx[tx.type.isin(["WIRE_IN", "PIX_IN"]) & (tx.amount >= C.PASS_THROUGH_MIN)]
    outs = tx[tx.type.isin(["WIRE_OUT", "PIX_OUT"])]
    alerts = []
    for r in ins.itertuples():
        window = outs[(outs.entity_id == r.entity_id) & (outs.date >= r.date)
                      & (outs.date <= r.date + pd.Timedelta(days=C.PASS_THROUGH_DAYS))]
        mirror = window[(window.amount >= 0.9 * r.amount) & (window.amount <= r.amount)]
        if not mirror.empty:
            o = mirror.iloc[0]
            alerts.append(_alert(r.entity_id, "R03_PASS_THROUGH", o.date, r.amount, f"{r.txn_id};{o.txn_id}",
                                 f"Inbound R$ {r.amount:,.0f} moved out ({o.amount / r.amount:.0%}) within "
                                 f"{C.PASS_THROUGH_DAYS} days"))
    return alerts


def r04_incompatible_volume(tx, entities):
    expected = entities.set_index("entity_id")["expected_monthly_volume"]
    inflows = tx[tx.type.isin(INFLOW)].copy()
    inflows["month"] = inflows.date.dt.to_period("M")
    monthly = inflows.groupby(["entity_id", "month"]).amount.sum().reset_index()
    alerts = []
    for r in monthly.itertuples():
        limit = C.VOLUME_MULTIPLE * expected.get(r.entity_id, float("inf"))
        if r.amount > limit:
            alerts.append(_alert(r.entity_id, "R04_INCOMPATIBLE_VOLUME", r.month.end_time, r.amount, "",
                                 f"Inflows {r.amount / expected[r.entity_id]:.1f}x the declared monthly volume"))
    return alerts


def r05_high_risk_country(tx):
    hr = tx[tx.counterparty_country.isin(C.HIGH_RISK_JURISDICTIONS)]
    return [_alert(r.entity_id, "R05_HIGH_RISK_COUNTRY", r.date, r.amount, r.txn_id,
                   f"{r.type} with counterparty in {r.counterparty_country}")
            for r in hr.itertuples()]


def run_rules(transactions: pd.DataFrame, entities: pd.DataFrame) -> pd.DataFrame:
    tx = transactions.copy()
    tx["date"] = pd.to_datetime(tx["date"])
    alerts = (r01_cash(tx) + r02_split_cash(tx) + r03_pass_through(tx)
              + r04_incompatible_volume(tx, entities) + r05_high_risk_country(tx))
    df = pd.DataFrame(alerts, columns=["entity_id", "rule", "event_date", "amount", "txn_ids", "detail"])
    df["selected_on"] = df.event_date + pd.Timedelta(days=1)  # daily D+1 monitoring run
    df = df.sort_values(["selected_on", "entity_id"]).reset_index(drop=True)
    df.insert(0, "alert_id", [f"AL{i + 1:04d}" for i in range(len(df))])
    return df
