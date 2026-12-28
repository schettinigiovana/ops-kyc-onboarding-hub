import pandas as pd

from src import cnpj, monitoring, screening, ubo
from src.risk import assess_entity


def test_cnpj_check_digits():
    assert cnpj.is_valid("11.222.333/0001-81")
    assert not cnpj.is_valid("11.222.333/0001-82")
    assert not cnpj.is_valid("11.111.111/1111-11")


def test_indirect_ubo_through_holding():
    own = pd.DataFrame([
        ("PA", "Person A", "PERSON", "H1", 60.0),
        ("PB", "Person B", "PERSON", "H1", 40.0),
        ("H1", "HoldCo", "COMPANY", "E1", 50.0),
        ("PC", "Person C", "PERSON", "E1", 50.0),
    ], columns=["owner_id", "owner_name", "owner_type", "owned_id", "pct"])
    reg, summary = ubo.build_register(pd.DataFrame({"entity_id": ["E1"]}), own)
    pct = reg.set_index("person_id").effective_pct
    assert pct["PA"] == 30.0 and pct["PB"] == 20.0 and pct["PC"] == 50.0
    assert set(reg[reg.is_ubo].person_id) == {"PA", "PC"}
    assert summary.iloc[0].layers == 2 and summary.iloc[0].identified_pct == 100.0


def test_nominee_leaves_ownership_unidentified():
    own = pd.DataFrame([
        ("N1", "Nominee Services Ltd", "COMPANY", "E1", 40.0),
        ("PA", "Person A", "PERSON", "E1", 60.0),
    ], columns=["owner_id", "owner_name", "owner_type", "owned_id", "pct"])
    _, summary = ubo.build_register(pd.DataFrame({"entity_id": ["E1"]}), own)
    assert summary.iloc[0].identified_pct == 60.0
    assert summary.iloc[0].ubo_flags.startswith("OWNERSHIP_NOT_FULLY_IDENTIFIED")


def test_name_matching_ignores_accents_order_and_suffixes():
    assert screening.similarity("João Guimarães", "GUIMARAES, JOAO") == 1.0
    assert screening.similarity("Silver Reef Capital Ltd", "SILVER REEF CAPITAL LIMITED") == 1.0
    assert 0.85 <= screening.similarity("Michael Ferraro", "Michael R. Ferraro") < 0.95
    assert screening.similarity("Ana Lacerda", "Viktor Halvorsen") < 0.5


def test_strong_sanctions_match_rejects():
    entity = pd.Series({"segment": "OFFSHORE_US", "tax_id": "REG-1", "jurisdiction": "Delaware, US",
                        "product": "Broker-Dealer US - Brokerage Account"})
    hits = pd.DataFrame([{"list_name": "SANCTIONS", "strength": "STRONG", "subject_name": "X Ltd"}])
    media = pd.DataFrame(columns=["topic"])
    result = assess_entity(entity, {"layers": 1, "identified_pct": 100.0, "ubo_flags": ""}, hits, media, [])
    assert result["risk_rating"] == "PROHIBITED" and result["decision"].startswith("REJECT")


def _tx(rows):
    return pd.DataFrame(rows, columns=["txn_id", "entity_id", "date", "type", "amount", "counterparty_country"])


def test_split_cash_deposits_trigger_alert():
    ent = pd.DataFrame({"entity_id": ["E1"], "expected_monthly_volume": [1_000_000]})
    tx = _tx([("T1", "E1", "2026-10-01", "CASH_DEPOSIT", 45_000, "Brazil"),
              ("T2", "E1", "2026-10-03", "CASH_DEPOSIT", 48_000, "Brazil")])
    assert list(monitoring.run_rules(tx, ent).rule) == ["R02_SPLIT_CASH"]
    single = _tx([("T1", "E1", "2026-10-01", "CASH_DEPOSIT", 49_000, "Brazil")])
    assert monitoring.run_rules(single, ent).empty


def test_pass_through_and_cash_threshold():
    ent = pd.DataFrame({"entity_id": ["E1"], "expected_monthly_volume": [1_000_000]})
    tx = _tx([("T1", "E1", "2026-10-01", "WIRE_IN", 500_000, "Brazil"),
              ("T2", "E1", "2026-10-02", "PIX_OUT", 480_000, "Brazil"),
              ("T3", "E1", "2026-10-10", "CASH_WITHDRAWAL", 50_000, "Brazil")])
    assert set(monitoring.run_rules(tx, ent).rule) == {"R03_PASS_THROUGH", "R01_CASH_50K"}
