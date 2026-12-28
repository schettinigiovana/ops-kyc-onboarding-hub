"""Customer / supplier risk rating and onboarding decision."""
import pandas as pd

from src import cnpj
from src.config import ELEVATED_JURISDICTIONS, HIGH_RISK_JURISDICTIONS, REVIEW_CYCLE_MONTHS

PRODUCT_POINTS = {"Cambio (FX)": 10, "FIDC - Cedente": 10, "Broker-Dealer US - Brokerage Account": 5}


def rate(points: int) -> str:
    if points >= 50:
        return "HIGH"
    if points >= 25:
        return "MEDIUM"
    return "LOW"


def assess_entity(entity, ubo_row: dict, hits: pd.DataFrame, media: pd.DataFrame, doc_exceptions: list) -> dict:
    points, drivers = 0, []
    exceptions = list(doc_exceptions)

    if entity.segment in ("BR_CORPORATE", "SUPPLIER_KYS") and not cnpj.is_valid(entity.tax_id):
        exceptions.append("INVALID_CNPJ: check digits do not match")

    sanctions = hits[hits.list_name == "SANCTIONS"]
    if (sanctions.strength == "STRONG").any():
        return {
            "risk_points": None, "risk_rating": "PROHIBITED",
            "risk_drivers": "Strong sanctions match: " + "; ".join(sanctions.subject_name.unique()),
            "exceptions": "; ".join(exceptions),
            "decision": "REJECT - escalate to Compliance (sanctions)",
            "next_review_months": None,
        }

    if entity.jurisdiction in HIGH_RISK_JURISDICTIONS:
        points += 40; drivers.append(f"High-risk jurisdiction ({entity.jurisdiction})")
    elif entity.jurisdiction in ELEVATED_JURISDICTIONS:
        points += 15; drivers.append(f"Offshore jurisdiction ({entity.jurisdiction})")
    if entity.segment == "OFFSHORE_US":
        points += 10; drivers.append("Offshore vehicle")
    if ubo_row["layers"] >= 3:
        points += 15; drivers.append(f"Complex structure ({ubo_row['layers']} layers)")
    if ubo_row["identified_pct"] < 99.99:
        points += 15; drivers.append("Ownership not fully identified")
    if not sanctions.empty:
        points += 30; drivers.append("Potential sanctions match - analyst review")
    if (hits.list_name == "PEP").any():
        points += 25; drivers.append("PEP related party")
    if (hits.list_name == "INTERNAL").any():
        points += 20; drivers.append("Internal restricted list")
    if not media.empty:
        points += 25; drivers.append("Adverse media: " + ", ".join(media.topic.unique()))
    if entity.product in PRODUCT_POINTS:
        points += PRODUCT_POINTS[entity.product]; drivers.append(f"Product ({entity.product})")

    rating = rate(points)
    if exceptions or ubo_row["ubo_flags"].startswith("OWNERSHIP_NOT"):
        decision = "PENDING - request documents / ownership info from RM"
        if ubo_row["ubo_flags"]:
            exceptions.append(ubo_row["ubo_flags"])
    elif rating == "HIGH":
        decision = "ENHANCED REVIEW - EDD and senior approval"
    else:
        decision = "APPROVE"
    return {
        "risk_points": points,
        "risk_rating": rating,
        "risk_drivers": "; ".join(drivers) or "No risk factors",
        "exceptions": "; ".join(exceptions),
        "decision": decision,
        "next_review_months": REVIEW_CYCLE_MONTHS[rating],
    }


def assess(entities, ubo_summary, hits, media, doc_exceptions) -> pd.DataFrame:
    ubo_by_id = ubo_summary.set_index("entity_id").to_dict("index")
    rows = []
    for e in entities.itertuples():
        result = assess_entity(
            e, ubo_by_id[e.entity_id],
            hits[hits.entity_id == e.entity_id],
            media[media.entity_id == e.entity_id],
            doc_exceptions.get(e.entity_id, []),
        )
        rows.append({"entity_id": e.entity_id, **result})
    return pd.DataFrame(rows)
