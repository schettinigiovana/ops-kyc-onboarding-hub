# Operations Hub: Onboarding, KYC/KYS and AML/CFT (PLD/FT) Control Desk

A Python and SQL back-office workflow covering the full client lifecycle:

**onboarding → documentary check → beneficial owner (UBO) → sanctions / PEP / adverse-media screening → risk rating → transaction monitoring → Coaf review queue → KPIs**

This project brings together my three earlier portfolio repositories in one pipeline:

| Earlier repo | What it adds here |
|---|---|
| [credit-onboarding-control-desk](https://github.com/schettinigiovana/credit-onboarding-control-desk) | Document checklist, CNPJ validation, control-desk decision rules |
| [b2b-credit-risk-analysis](https://github.com/schettinigiovana/b2b-credit-risk-analysis) | Points-based scorecard, used here as a customer risk rating |
| [onboarding-kpi-sla-sql](https://github.com/schettinigiovana/onboarding-kpi-sla-sql) | SQL indicators for SLA, exceptions and backlog |

> Portfolio project with **fictitious data only**. I built it with the help of AI tools. All names, tax IDs, lists and news items are randomly generated. In production, screening would use official lists (OFAC SDN, UN Security Council, etc.) through a licensed provider.

---

## Resumo em português

Projeto de portfólio que simula a rotina de uma mesa de Operações e Compliance em uma instituição financeira. O pipeline cobre três etapas:

- **Cadastro:** abertura de cadastro de clientes PJ no Brasil, de entidades offshore para uma corretora nos EUA (Onboarding US) e de fornecedores (KYS).
- **Análise:** checagem documental, identificação do beneficiário final através de várias camadas societárias e consulta a listas restritivas, sanções, PEP e mídia negativa. Com isso, o pipeline gera uma classificação de risco e uma decisão de cadastro.
- **Monitoramento:** regras de PLD/FT baseadas na Circular BCB 3.978/2020 e na Carta Circular 4.001/2020. As regras geram uma fila de análise com prazos de comunicação ao Coaf, dossiês em rascunho e indicadores em SQL (SLA, conversão de alertas, prazos de 45 dias e de D+1 útil).

O pipeline prepara as evidências e organiza a fila. A decisão final de comunicar ou arquivar é sempre do analista.

---

## Pipeline

| Step | Module | What it does |
|---|---|---|
| 1. Documents | `src/documents.py` | Required documents by segment (BR corporate, offshore entity, supplier). Flags missing and out-of-date items, such as a Certificate of Good Standing older than 180 days or an expired CND. |
| 2. Tax ID | `src/cnpj.py` | Checks CNPJ check digits (reused from repo 1). |
| 3. UBO | `src/ubo.py` | Walks multi-layer ownership chains (person → BVI HoldCo → Cayman TopCo → client) and computes effective ownership. Flags UBOs at 25% or more, ownership that is not fully identified (for example, nominee shareholders) and cases with no UBO, where a control person must be identified. |
| 4. Screening | `src/screening.py` | Fuzzy name matching that ignores accents, punctuation, legal suffixes and word order (`GUIMARAES, JOAO` = `João Guimarães`). Checks sanctions, PEP and internal lists plus adverse media. Hits are classed as STRONG or POTENTIAL; potential hits go to analyst review. |
| 5. Risk & decision | `src/risk.py` | Points model covering jurisdiction, offshore vehicle, structure layers, PEP, adverse media and product. Rates each entity LOW, MEDIUM, HIGH or PROHIBITED and decides APPROVE, PENDING documents, ENHANCED REVIEW (EDD) or REJECT. Also sets the KYC refresh cycle: 36, 24 or 12 months. |
| 6. Monitoring | `src/monitoring.py` | Runs the five transaction rules listed below. |
| 7. Coaf queue | `src/case_queue.py` | Groups alerts into cases with a priority score and a deadline: 45 days for analysis, and the next business day for reporting. |
| 8. KPIs | `sql/*.sql` | Six SQLite queries: onboarding SLA, risk mix, screening hit rate, AML/CFT indicators by rule, deadline compliance and backlog aging. |
| 9. Reporting | `src/run_pipeline.py` | Produces an Excel report with 13 tabs, charts, a KPI summary in Markdown and draft case dossiers. |

### Monitoring rules (step 6)

| Rule | Scenario | Reference |
|---|---|---|
| R01 | Cash operation of R$ 50k or more | Objective report to Coaf by the next business day (art. 49) |
| R02 | Cash deposits just under R$ 50k within about 5 business days | Splitting to avoid reporting (Carta Circular 4.001) |
| R03 | Inbound funds moved out (90–100%) within 2 days | Pass-through activity |
| R04 | Monthly inflows above 3x the volume declared at onboarding | Activity incompatible with the declared profile |
| R05 | Counterparty in a high-risk jurisdiction | FATF call-for-action list |

## Results on the sample data (as of 2026-12-15)

![Onboarding SLA](outputs/onboarding_sla_by_segment.png)
![Alerts by rule](outputs/alerts_by_rule.png)

**Onboarding:** 120 requests and 356 subjects screened.

| Segment | Within SLA | First time right | Pending documents |
|---|---:|---:|---:|
| BR corporate (48h SLA) | 80.0% | 77.8% | 10 |
| Offshore US Broker-Dealer (120h SLA) | 72.0% | 62.5% | 15 |
| Supplier KYS (72h SLA) | 93.5% | 88.6% | 4 |

**Screening and decisions:**
- **Rejected:** 1 entity, after a strong sanctions match where the listed name differed only by its legal suffix (`LLC` vs `LIMITED`).
- **Enhanced review:** 3 entities, triggered by a potential sanctions match (`Michael R. Ferraro`), a PEP, or adverse media.
- **Other outcomes:** 87 approved and 29 pending documents or ownership information. Offshore entities with nominee shareholders are held until the ultimate owners are identified.

**AML/CFT monitoring:**
- **Volume:** 39 alerts became 38 cases. 21 were reported to Coaf (9 cash reports and 12 suspicious-activity reports), 12 were closed with no suspicion and 5 are still open.
- **Deadlines:** 100% of concluded suspicious-activity analyses finished within 45 days. 92% of suspicious-activity reports and 89% of cash reports were sent by the next business day, so the cash report flow is where the process should improve first.

Full tables are in [`outputs/kpi_summary.md`](outputs/kpi_summary.md). A sample dossier is in [`outputs/cases/`](outputs/cases/).

> Analyst outcomes in the case queue (reported or closed, and the dates) are **simulated** (`simulate_analyst_reviews`) so the KPIs have history to measure. The rules, deadlines and indicators are computed.

## How to run

```bash
pip install -r requirements.txt
python data/generate_sample_data.py   # fictitious data, fixed seed
python -m src.run_pipeline            # outputs/ops_hub_report.xlsx, charts, dossiers, KPIs
python -m pytest -q                   # 7 tests
```

The outputs are CSV and Excel, so they can feed a Power BI dashboard directly. All thresholds (SLA, 25% UBO, match scores, rule limits) live in `src/config.py`.

## Regulatory references

- **Brazil:** Lei 9.613/1998; Circular BCB 3.978/2020 (KYC, 25% beneficial owner, 45-day selection and analysis deadlines, Coaf reporting); Carta Circular BCB 4.001/2020 (suspicious scenarios); Resolução CVM 50/2021 (securities market).
- **US Broker-Dealer onboarding:** Customer Identification Program (31 CFR 1023.220), CDD / Beneficial Ownership Rule at 25% (31 CFR 1010.230), OFAC sanctions screening, Form W-8BEN-E for foreign entities.

## Structure

```
data/generate_sample_data.py   fictitious entities, ownership, documents, lists, media, transactions
src/                           config, documents, cnpj, ubo, screening, risk, monitoring, case_queue, run_pipeline
sql/                           01-06 KPI queries (SQLite)
tests/test_hub.py              UBO maths, name matching, sanctions rejection, monitoring rules, CNPJ
outputs/                       charts, KPI summary, sample dossiers (Excel and CSV are generated locally)
```

Author: Giovana Schettini · [LinkedIn](https://www.linkedin.com/in/giovana-schettini/)
