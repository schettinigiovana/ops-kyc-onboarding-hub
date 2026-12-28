"""End-to-end run: onboarding -> UBO -> screening -> risk rating -> monitoring -> Coaf queue -> KPIs.

Usage:
    python data/generate_sample_data.py
    python -m src.run_pipeline
"""
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

from src import case_queue, documents, monitoring, risk, screening, ubo  # noqa: E402
from src.config import AS_OF, SLA_HOURS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA, SQL, OUT = ROOT / "data", ROOT / "sql", ROOT / "outputs"


def load():
    read = lambda name, **kw: pd.read_csv(DATA / f"{name}.csv", **kw)  # noqa: E731
    return {
        "entities": read("entities", parse_dates=["received_at", "decided_at"]),
        "ownership": read("ownership"),
        "documents": read("documents", parse_dates=["issue_date"]),
        "watchlist": read("watchlist"),
        "media": read("adverse_media"),
        "transactions": read("transactions", parse_dates=["date"]),
    }


def build_subjects(entities, register):
    ent = entities[["entity_id", "legal_name"]].rename(columns={"legal_name": "subject_name"})
    ent = ent.assign(subject_id=ent.entity_id, role="ENTITY")
    ppl = register.rename(columns={"person_id": "subject_id", "person_name": "subject_name"})
    ppl = ppl.assign(role=ppl.is_ubo.map({True: "UBO", False: "SHAREHOLDER"}))
    return pd.concat([ent, ppl[["entity_id", "subject_id", "subject_name", "role"]]], ignore_index=True)


def save_chart(fig, path):
    fig.savefig(path, dpi=80, bbox_inches="tight")
    plt.close(fig)
    Image.open(path).convert("RGB").quantize(colors=24, method=Image.Quantize.FASTOCTREE).save(path)


def charts(kpis):
    sla = kpis["01_onboarding_sla"]
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    bars = ax.barh(sla.segment, sla.within_sla_pct, color="#1f4e79")
    ax.axvline(80, color="#c00000", linestyle="--", linewidth=1)
    ax.text(81, 2.42, "target 80%", color="#c00000", fontsize=8)
    ax.bar_label(bars, fmt="%.0f%%", padding=3, fontsize=9)
    ax.set_xlim(0, 105)
    ax.set_title("Onboarding decisions within SLA, by segment", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    save_chart(fig, OUT / "onboarding_sla_by_segment.png")

    pl = kpis["04_pldft_indicators"].sort_values("alerts")
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    ax.barh(pl.rule, pl.alerts, color="#9dc3e6", label="Alerts")
    ax.barh(pl.rule, pl.reported_to_coaf, color="#1f4e79", label="Reported to Coaf")
    ax.set_title("Monitoring alerts and Coaf reports, by rule", fontsize=11)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    save_chart(fig, OUT / "alerts_by_rule.png")


def dossier(case, entities, decisions, register, alerts, transactions):
    e = entities.set_index("entity_id").loc[case.entity_id]
    d = decisions.set_index("entity_id").loc[case.entity_id]
    owners = register[register.entity_id == case.entity_id].sort_values("effective_pct", ascending=False)
    al = alerts[alerts.alert_id.isin(case.alert_ids.split(", "))]
    tx = transactions[transactions.entity_id == case.entity_id]
    lines = [
        f"# Case {case.case_id} - analysis dossier (DRAFT, fictitious data)",
        "",
        "> Confidential. Do not inform the client or third parties (Lei 9.613/1998, art. 11, II).",
        "",
        "## 1. Client profile",
        f"- **Entity:** {e.legal_name} ({case.entity_id}) - {e.segment}, {e.jurisdiction}",
        f"- **Product:** {e['product']} | **Declared monthly volume:** R$ {e.expected_monthly_volume:,.0f}",
        f"- **Risk rating:** {d.risk_rating} - {d.risk_drivers}",
        "",
        "## 2. Ownership / UBO",
        "| Person | Effective % | Layers | UBO |",
        "|---|---:|---:|:---:|",
        *[f"| {o.person_name} | {o.effective_pct:.1f}% | {o.layers} | {'Yes' if o.is_ubo else '-'} |"
          for o in owners.itertuples()],
        "",
        "## 3. Alerts in this case",
        "| Alert | Rule | Date | Amount (R$) | Detail |",
        "|---|---|---|---:|---|",
        *[f"| {a.alert_id} | {a.rule} | {a.event_date:%Y-%m-%d} | {a.amount:,.2f} | {a.detail} |"
          for a in al.itertuples()],
        "",
        "## 4. Account activity (monitoring period)",
        f"- Transactions: {len(tx)} | Inflows: R$ {tx[tx.type.isin(monitoring.INFLOW)].amount.sum():,.0f}"
        f" | Outflows: R$ {tx[~tx.type.isin(monitoring.INFLOW)].amount.sum():,.0f}",
        "",
        "## 5. Deadlines",
        f"- Selected on {case.selected_on:%Y-%m-%d}; analysis due by **{case.due_date:%Y-%m-%d}** "
        f"(45 days, BCB Circular 3.978/2020, art. 43). If reported: Coaf communication by the next business day.",
        "",
        "## 6. Analyst checklist",
        "- [ ] Compare activity with declared revenue / economic capacity and KYC profile",
        "- [ ] Request supporting documents (contracts, invoices, origin of funds) through the RM",
        "- [ ] Check counterparties, related parties and previous cases",
        "- [ ] Re-run sanctions, PEP and adverse-media screening",
        "- [ ] Conclusion: report to Coaf (Siscoaf) or close with documented rationale",
        "",
        "## 7. Analyst opinion",
        "_To be completed by the analyst. The tool prepares the evidence; the decision is human._",
    ]
    return "\n".join(lines) + "\n"


def main():
    d = load()
    ent = d["entities"]

    doc_exc = documents.check_all(ent, d["documents"], AS_OF)
    register, ubo_summary = ubo.build_register(ent, d["ownership"])
    subjects = build_subjects(ent, register)
    hits = screening.screen(subjects, d["watchlist"])
    media = screening.adverse_media(subjects, d["media"])
    decisions = risk.assess(ent, ubo_summary, hits, media, doc_exc)

    onb = ent.merge(decisions, on="entity_id").merge(ubo_summary, on="entity_id")
    onb.loc[onb.decision.str.startswith("PENDING"), "decided_at"] = pd.NaT  # still waiting for documents
    onb["tat_hours"] = ((onb.decided_at - onb.received_at).dt.total_seconds() / 3600).round(1)
    onb["within_sla"] = (onb.tat_hours <= onb.segment.map(SLA_HOURS)).astype(int)

    alerts = monitoring.run_rules(d["transactions"], ent)
    cases = case_queue.build_cases(alerts, ent, decisions)
    cases = case_queue.simulate_analyst_reviews(cases, AS_OF)
    queue = case_queue.open_queue(cases)

    con = sqlite3.connect(":memory:")
    to_sql = lambda df: df.assign(**{c: df[c].astype(str).where(df[c].notna(), None)  # noqa: E731
                                     for c in df.select_dtypes(include=["datetime64[ns]"]).columns})
    for name, df in {"onboarding": onb, "subjects": subjects, "screening_hits": hits,
                     "alerts": alerts, "cases": cases}.items():
        to_sql(df).to_sql(name, con, index=False)
    kpis = {f.stem: pd.read_sql_query(f.read_text(), con) for f in sorted(SQL.glob("*.sql"))}

    OUT.mkdir(exist_ok=True)
    (OUT / "cases").mkdir(exist_ok=True)
    for old in (OUT / "cases").glob("*.md"):
        old.unlink()
    charts(kpis)

    with pd.ExcelWriter(OUT / "ops_hub_report.xlsx", engine="openpyxl") as xw:
        cols = ["entity_id", "segment", "legal_name", "jurisdiction", "product", "risk_rating", "risk_points",
                "decision", "risk_drivers", "exceptions", "layers", "identified_pct", "ubo_count",
                "next_review_months", "received_at", "decided_at", "tat_hours", "within_sla"]
        onb[cols].to_excel(xw, sheet_name="Onboarding_Decisions", index=False)
        register.to_excel(xw, sheet_name="UBO_Register", index=False)
        hits.to_excel(xw, sheet_name="Screening_Hits", index=False)
        media.to_excel(xw, sheet_name="Adverse_Media", index=False)
        alerts.to_excel(xw, sheet_name="Alerts", index=False)
        cases.to_excel(xw, sheet_name="Cases", index=False)
        queue.to_excel(xw, sheet_name="Coaf_Review_Queue", index=False)
        for name, df in kpis.items():
            df.to_excel(xw, sheet_name=("KPI_" + name)[:31], index=False)
        for ws in xw.sheets.values():
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = min(
                    60, max(10, max(len(str(c.value or "")) for c in col[:200]) + 2))

    onb[cols].to_csv(OUT / "onboarding_decisions.csv", index=False)
    queue.to_csv(OUT / "coaf_review_queue.csv", index=False)

    md = [f"# KPI summary (as of {AS_OF:%Y-%m-%d}, fictitious data)", ""]
    for name, df in kpis.items():
        md += [f"## {name}", "", df.to_markdown(index=False), ""]
    (OUT / "kpi_summary.md").write_text("\n".join(md))

    for case in queue.head(3).itertuples():
        (OUT / "cases" / f"{case.case_id}.md").write_text(
            dossier(case, ent, decisions, register, alerts, d["transactions"]))

    print(f"Entities: {len(ent)} | subjects screened: {len(subjects)} | screening hits: {len(hits)} "
          f"| adverse media: {len(media)}")
    print("Decisions:", onb.decision.str.split(" ").str[0].value_counts().to_dict())
    print("Risk:", onb.risk_rating.value_counts().to_dict())
    print(f"Alerts: {len(alerts)} | cases: {len(cases)} | status: {cases.status.value_counts().to_dict()}")
    for name, df in kpis.items():
        print(f"\n== {name} ==\n{df.to_string(index=False)}")


if __name__ == "__main__":
    main()
