"""Documentary checklist by segment: flags missing and out-of-date documents."""
from datetime import date

import pandas as pd

# doc_type -> maximum age in days (None = no expiry check)
REQUIRED_DOCS = {
    "BR_CORPORATE": {
        "Contrato Social / Estatuto": None,
        "Cartao CNPJ": 90,
        "Comprovante de Endereco": 90,
        "Documento dos Representantes": None,
        "Demonstracoes Financeiras": 365,
    },
    "OFFSHORE_US": {
        "Certificate of Incorporation": None,
        "Memorandum and Articles of Association": None,
        "Register of Directors": 365,
        "Register of Members / Shareholders": 365,
        "Certificate of Good Standing": 180,
        "Form W-8BEN-E": 1095,
        "UBO ID Documents": None,
    },
    "SUPPLIER_KYS": {
        "Cartao CNPJ": 90,
        "Contrato Social / Estatuto": None,
        "CND Federal": 180,
        "Questionario de Integridade": 365,
        "Dados Bancarios": None,
    },
}


def check_entity(segment: str, entity_docs: pd.DataFrame, as_of: date) -> list:
    """Return exceptions such as 'MISSING: Form W-8BEN-E' or 'EXPIRED: Certificate of Good Standing'."""
    exceptions = []
    received = {row.doc_type: row for row in entity_docs.itertuples() if bool(row.received)}
    for doc_type, max_age in REQUIRED_DOCS[segment].items():
        doc = received.get(doc_type)
        if doc is None:
            exceptions.append(f"MISSING: {doc_type}")
        elif max_age is not None and pd.notna(doc.issue_date):
            age = (pd.Timestamp(as_of) - pd.Timestamp(doc.issue_date)).days
            if age > max_age:
                exceptions.append(f"EXPIRED: {doc_type} ({age} days, max {max_age})")
    return exceptions


def check_all(entities: pd.DataFrame, documents: pd.DataFrame, as_of: date) -> dict:
    by_entity = {eid: g for eid, g in documents.groupby("entity_id")}
    empty = documents.iloc[0:0]
    return {
        e.entity_id: check_entity(e.segment, by_entity.get(e.entity_id, empty), as_of)
        for e in entities.itertuples()
    }
