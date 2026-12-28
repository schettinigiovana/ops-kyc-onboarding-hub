"""Generate FICTITIOUS sample data for the hub (fixed seed, fully reproducible).

All names, tax IDs, lists and news items are randomly generated. Any resemblance to real
people or companies is coincidental. Real screening would use official lists (OFAC SDN,
UN Security Council, etc.) through a licensed provider.
"""
import random
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import cnpj  # noqa: E402
from src.config import AS_OF, SLA_HOURS  # noqa: E402
from src.documents import REQUIRED_DOCS  # noqa: E402

SEED = 42
OUT = ROOT / "data"

FIRST = ["Ana", "Bruno", "Carla", "Diego", "Eduarda", "Felipe", "Gabriela", "Henrique", "Isabela", "João",
         "Larissa", "Marcos", "Natália", "Otávio", "Paula", "Rafael", "Sofia", "Thiago", "Vanessa", "Wagner",
         "Camila", "Lucas", "Mariana", "Pedro", "Renata", "Gustavo", "Beatriz", "André", "Juliana", "Rodrigo"]
LAST = ["Almeida", "Barbosa", "Cardoso", "Duarte", "Esteves", "Fonseca", "Guimarães", "Henriques", "Lacerda",
        "Macedo", "Nogueira", "Oliveira", "Pacheco", "Queiroz", "Rezende", "Sampaio", "Teixeira", "Valadares",
        "Xavier", "Zanetti", "Moraes", "Peixoto", "Siqueira", "Coutinho", "Brandão"]
INTL_FIRST = ["Daniel", "Sarah", "Michael", "Laura", "Javier", "Lucía", "Martín", "Emily", "Thomas", "Olivia"]
INTL_LAST = ["Whitmore", "Calloway", "Ferraro", "Montalvo", "Ashford", "Delacroix", "Brennan", "Iturbe",
             "Kessler", "Lindqvist"]
BR_WORDS = ["Alvorada", "Bandeirantes", "Cerrado", "Horizonte", "Ipê", "Jequitibá", "Mantiqueira", "Paranaíba",
            "Quaresma", "Sabará", "Tropeiro", "Vereda", "Aroeira", "Buriti", "Carnaúba", "Guará", "Jatobá",
            "Pequi", "Sucupira", "Umbuzeiro"]
BR_SECTORS = ["Comércio de Alimentos", "Logística", "Tecnologia", "Engenharia", "Distribuidora",
              "Serviços Médicos", "Agronegócio", "Importadora", "Construtora", "Consultoria"]
OFF_WORDS = ["Atlantic Ridge", "Blue Harbor", "Coral Bay", "Northgate", "Silver Reef", "Windward",
             "Granite Peak", "Seabright", "Ironwood", "Kingfisher", "Larkspur", "Meridian Cove"]
OFF_JUR = [("Cayman Islands", "Ltd", 30), ("British Virgin Islands", "Limited", 30), ("Delaware, US", "LLC", 20),
           ("Panama", "Corp", 10), ("Bahamas", "Ltd", 5), ("Uruguay", "S.A.", 5)]
BR_PRODUCTS = ["Conta PJ / Cash Management", "FIDC - Cedente", "Credito Corporate", "Cambio (FX)",
               "Fundos de Investimento"]
SUPPLIER_CATS = ["TI", "Facilities", "Marketing", "Consultoria", "Grafica"]


class Gen:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.used_names = set()
        self.person_seq = 0
        self.holding_seq = 0

    def unique(self, make):
        for _ in range(200):
            name = make()
            if name not in self.used_names:
                self.used_names.add(name)
                return name
        raise RuntimeError("name space exhausted")

    def person(self, intl=False):
        r = self.rng
        first, last = (INTL_FIRST, INTL_LAST) if intl else (FIRST, LAST)
        name = self.unique(lambda: f"{r.choice(first)} {r.choice(last)}" if intl
                           else f"{r.choice(first)} {' '.join(r.sample(last, 2))}")
        self.person_seq += 1
        return f"P{self.person_seq:04d}", name

    def holding(self, name):
        self.holding_seq += 1
        return f"H{self.holding_seq:04d}", name

    def split(self, n, total=100.0):
        cuts = sorted(self.rng.uniform(10, total - 10) for _ in range(n - 1))
        parts = [b - a for a, b in zip([0] + cuts, cuts + [total])]
        parts = [round(p, 1) for p in parts]
        parts[-1] = round(total - sum(parts[:-1]), 1)
        return parts


def business_datetime(rng, start: date, end: date) -> datetime:
    while True:
        d = start + timedelta(days=rng.randint(0, (end - start).days))
        if d.weekday() < 5:
            return datetime(d.year, d.month, d.day, rng.randint(9, 17), rng.choice([0, 15, 30, 45]))


def main():
    g = Gen(SEED)
    rng = g.rng
    segments = ["BR_CORPORATE"] * 45 + ["OFFSHORE_US"] * 40 + ["SUPPLIER_KYS"] * 35
    rng.shuffle(segments)

    entities, ownership, documents = [], [], []
    offshore_ids, br_ids, persons_by_entity = [], [], {}

    def own(owner_id, owner_name, owner_type, owned_id, pct):
        ownership.append({"owner_id": owner_id, "owner_name": owner_name, "owner_type": owner_type,
                          "owned_id": owned_id, "pct": pct})

    for i, seg in enumerate(segments, start=1):
        eid = f"E{i:04d}"
        if seg == "OFFSHORE_US":
            jur, suffix, _ = rng.choices(OFF_JUR, weights=[j[2] for j in OFF_JUR])[0]
            base = g.unique(lambda: f"{rng.choice(OFF_WORDS)} {rng.choice(['Capital', 'Investments', 'Partners', 'Ventures'])}")
            name = f"{base} {suffix}"
            tax_id = f"REG-{rng.randint(100000, 999999)}"
            product = "Broker-Dealer US - Brokerage Account"
            volume = round(rng.uniform(100_000, 3_000_000), -3)
        else:
            name = g.unique(lambda: f"{rng.choice(BR_WORDS)} {rng.choice(BR_SECTORS)} {rng.choice(['Ltda', 'Ltda', 'S.A.'])}")
            tax_id = cnpj.generate(rng)
            jur = "Brazil"
            if seg == "BR_CORPORATE":
                product = rng.choice(BR_PRODUCTS)
                volume = round(rng.uniform(200_000, 5_000_000), -3)
            else:
                product = f"Fornecedor - {rng.choice(SUPPLIER_CATS)}"
                volume = round(rng.uniform(10_000, 300_000), -3)
        received = business_datetime(rng, date(2026, 9, 1), date(2026, 12, 12))
        entities.append({"entity_id": eid, "segment": seg, "legal_name": name, "tax_id": tax_id,
                         "jurisdiction": jur, "product": product, "expected_monthly_volume": volume,
                         "received_at": received, "relationship_manager": rng.choice(["RM-01", "RM-02", "RM-03", "RM-04"])})

        # ---- ownership structures ----
        persons = []
        if seg == "OFFSHORE_US":
            intl = rng.random() < 0.35
            holdco_id, holdco = g.holding(f"{name.split()[0]} {name.split()[1]} Holdings Limited")
            own(holdco_id, holdco, "COMPANY", eid, 100.0)
            parent_id, parent = holdco_id, holdco
            if rng.random() < 0.3:  # extra layer
                top_id, top = g.holding(f"{name.split()[0]} Group Ltd")
                own(top_id, top, "COMPANY", holdco_id, 100.0)
                parent_id = top_id
            free = 100.0
            if rng.random() < 0.2:  # part held by a nominee with no disclosed owners
                nom_pct = round(rng.uniform(20, 45), 1)
                nid, nname = g.holding(f"Nominee Services {rng.randint(10, 99)} Ltd")
                own(nid, nname, "COMPANY", parent_id, nom_pct)
                free -= nom_pct
            n = rng.choice([1, 2, 2, 3])
            for pct in g.split(n, free) if n > 1 else [free]:
                pid, pname = g.person(intl)
                own(pid, pname, "PERSON", parent_id, pct)
                persons.append((pid, pname))
            offshore_ids.append(eid)
        elif seg == "BR_CORPORATE":
            if rng.random() < 0.05:  # widely held: nobody above 25%
                for _ in range(5):
                    pid, pname = g.person()
                    own(pid, pname, "PERSON", eid, 20.0)
                    persons.append((pid, pname))
            elif rng.random() < 0.3:
                hid, hname = g.holding(f"{name.split()[0]} Participações Ltda")
                hpct = round(rng.uniform(60, 90), 1)
                own(hid, hname, "COMPANY", eid, hpct)
                for pct in g.split(2):
                    pid, pname = g.person()
                    own(pid, pname, "PERSON", hid, pct)
                    persons.append((pid, pname))
                pid, pname = g.person()
                own(pid, pname, "PERSON", eid, round(100 - hpct, 1))
                persons.append((pid, pname))
            else:
                n = rng.choice([1, 2, 2, 3])
                for pct in g.split(n) if n > 1 else [100.0]:
                    pid, pname = g.person()
                    own(pid, pname, "PERSON", eid, pct)
                    persons.append((pid, pname))
            br_ids.append(eid)
        else:
            n = rng.choice([1, 2])
            for pct in g.split(n) if n > 1 else [100.0]:
                pid, pname = g.person()
                own(pid, pname, "PERSON", eid, pct)
                persons.append((pid, pname))
        persons_by_entity[eid] = persons

        # ---- documents ----
        p_missing, p_expired = 0.04, 0.03
        for doc_type, max_age in REQUIRED_DOCS[seg].items():
            if rng.random() < p_missing:
                documents.append({"entity_id": eid, "doc_type": doc_type, "received": False, "issue_date": None})
                continue
            limit = max_age or 1500
            age = rng.randint(max_age + 5, max_age + 120) if (max_age and rng.random() < p_expired) \
                else rng.randint(5, int(limit * 0.8))
            documents.append({"entity_id": eid, "doc_type": doc_type, "received": True,
                              "issue_date": AS_OF - timedelta(days=age)})

    ent = pd.DataFrame(entities)

    # two typos in CNPJ (wrong check digit)
    for idx in rng.sample(list(ent.index[ent.segment != "OFFSHORE_US"]), 2):
        d = cnpj.only_digits(ent.at[idx, "tax_id"])
        ent.at[idx, "tax_id"] = cnpj.format_cnpj(d[:-1] + str((int(d[-1]) + 1) % 10))

    # ---- restrictive lists (fictitious) ----
    watch = []
    for _ in range(25):
        watch.append({"list_name": rng.choice(["SANCTIONS", "PEP", "INTERNAL"]),
                      "name": f"{rng.choice(['Viktor', 'Omar', 'Elena', 'Igor', 'Farid', 'Marta', 'Nikolai', 'Selma'])} "
                              f"{rng.choice(['Halvorsen', 'Kovalenko', 'Rahimi', 'Petrescu', 'Mardini', 'Szabo', 'Okonkwo', 'Varga'])}",
                      "country": rng.choice(["XX", "YY", "ZZ"])})
    for w in ["Orion Freight Trading LLC", "Black Lantern Shipping Ltd", "Nova Estrela Câmbio Ltda"]:
        watch.append({"list_name": "SANCTIONS", "name": w, "country": "XX"})

    sanctioned = ent[ent.segment == "OFFSHORE_US"].iloc[3]
    variant = sanctioned.legal_name.rsplit(" ", 1)[0] + " Limited"
    watch.append({"list_name": "SANCTIONS", "name": variant.upper(), "country": "XX"})

    off_people = [p for e in offshore_ids for p in persons_by_entity[e]]
    br_people = [p for e in br_ids for p in persons_by_entity[e]]
    potential = rng.choice([p for p in off_people if len(p[1].split()) == 2])
    first, *rest = potential[1].split()
    watch.append({"list_name": "SANCTIONS", "name": f"{first} R. {' '.join(rest)}", "country": "XX"})

    pep_people = rng.sample(br_people, 2) + rng.sample(off_people, 1)
    for k, (pid, pname) in enumerate(pep_people):
        parts = pname.split()
        listed = pname if k == 0 else f"{parts[-1]}, {' '.join(parts[:-1])}"
        listed = listed.replace("ã", "a").replace("é", "e").replace("ô", "o").replace("í", "i").replace("á", "a")
        watch.append({"list_name": "PEP", "name": listed.upper(), "country": "BR"})

    internal = rng.choice(br_people)
    watch.append({"list_name": "INTERNAL", "name": internal[1], "country": "BR"})

    # ---- adverse media (fictitious) ----
    media_subjects = [rng.choice(br_ids), None, None]
    media_people = rng.sample(br_people + off_people, 2)
    media = [{"name": ent.set_index("entity_id").at[media_subjects[0], "legal_name"],
              "topic": "tax fraud investigation", "source": "Fictitious Daily", "published_on": date(2026, 8, 14)}]
    for (pid, pname), topic in zip(media_people, ["corruption probe", "money laundering indictment"]):
        media.append({"name": pname, "topic": topic, "source": "Fictitious Wire", "published_on": date(2026, 6, 2)})
    media.append({"name": "Carlos Alberto Mendes Pacheco", "topic": "fraud", "source": "Fictitious Wire",
                  "published_on": date(2025, 11, 20)})

    # ---- transactions (Sep-Nov 2026) for BR corporate and offshore clients ----
    tx = []

    def add(eid, d, typ, amount, country="Brazil"):
        tx.append({"txn_id": f"T{len(tx) + 1:05d}", "entity_id": eid, "date": d, "type": typ,
                   "amount": round(amount, 2), "counterparty_country": country})

    clients = ent[ent.segment.isin(["BR_CORPORATE", "OFFSHORE_US"]) & (ent.entity_id != sanctioned.entity_id)]
    clients = clients[clients.received_at < datetime(2026, 11, 1)]
    for c in clients.itertuples():
        offshore = c.segment == "OFFSHORE_US"
        for month in (9, 10, 11):
            start = max(date(2026, month, 1), c.received_at.date() + timedelta(days=3))
            end = date(2026, month, 30)
            if start > end:
                continue
            inflow_target = c.expected_monthly_volume * rng.uniform(0.6, 1.2)
            n_in = rng.randint(3, 6)
            for _ in range(n_in):
                d = start + timedelta(days=rng.randint(0, (end - start).days))
                typ = "WIRE_IN" if offshore else rng.choice(["PIX_IN", "PIX_IN", "WIRE_IN"])
                add(c.entity_id, d, typ, inflow_target / n_in * rng.uniform(0.6, 1.4),
                    rng.choice(["United States", "United States", "Cayman Islands", "Brazil"]) if offshore else "Brazil")
            n_out = rng.randint(12, 20)
            for _ in range(n_out):
                d = start + timedelta(days=rng.randint(0, (end - start).days))
                typ = "WIRE_OUT" if offshore else rng.choice(["PIX_OUT", "PIX_OUT", "WIRE_OUT"])
                add(c.entity_id, d, typ, inflow_target / n_out * rng.uniform(0.4, 1.1),
                    rng.choice(["United States", "Brazil"]) if offshore else "Brazil")

    br_clients = list(clients[clients.segment == "BR_CORPORATE"].entity_id)
    off_clients = list(clients[clients.segment == "OFFSHORE_US"].entity_id)
    picks = rng.sample(br_clients, 9)
    for eid in picks[:3]:                      # split cash deposits
        d0 = date(2026, rng.choice([9, 10, 11]), rng.randint(1, 20))
        for k in range(rng.choice([2, 3])):
            add(eid, d0 + timedelta(days=2 * k), "CASH_DEPOSIT", rng.uniform(42_000, 49_900))
    for eid in picks[3:6]:                     # cash operations >= R$ 50k
        add(eid, date(2026, rng.choice([9, 10, 11]), rng.randint(1, 28)),
            rng.choice(["CASH_DEPOSIT", "CASH_WITHDRAWAL"]), rng.uniform(50_000, 120_000))
    for eid in picks[6:8]:                     # pass-through
        d0 = date(2026, rng.choice([10, 11]), rng.randint(1, 25))
        amount = rng.uniform(250_000, 900_000)
        add(eid, d0, "WIRE_IN", amount)
        add(eid, d0 + timedelta(days=1), "PIX_OUT", amount * rng.uniform(0.92, 0.99))
    # benign activity that still triggers rules (expected false positives for analysts to clear)
    for _ in range(14):                        # legitimate same-week receipt and payment
        eid = rng.choice(br_clients + off_clients)
        d0 = date(2026, rng.choice([9, 10, 11]), rng.randint(1, 26))
        amount = rng.uniform(120_000, 600_000)
        add(eid, d0, "WIRE_IN", amount)
        add(eid, d0 + timedelta(days=rng.choice([1, 2])), "WIRE_OUT", amount * rng.uniform(0.9, 0.99))
    for eid in rng.sample(br_clients, 6):      # payroll cash withdrawals / retail cash deposits
        add(eid, date(2026, rng.choice([9, 10, 11]), rng.randint(1, 28)),
            rng.choice(["CASH_DEPOSIT", "CASH_WITHDRAWAL"]), rng.uniform(50_000, 90_000))
    for eid in rng.sample(br_clients, 4):      # two large cash deposits in a week
        d0 = date(2026, rng.choice([9, 10, 11]), rng.randint(1, 20))
        for k in range(2):
            add(eid, d0 + timedelta(days=3 * k), "CASH_DEPOSIT", rng.uniform(40_000, 49_000))
    exp = ent.set_index("entity_id").expected_monthly_volume
    for eid in rng.sample(br_clients, 3):      # seasonal peak above the declared volume
        for k in range(3):
            add(eid, date(2026, 10, 3 + 7 * k), "PIX_IN", exp[eid] * 1.3)
    for eid in [picks[8]] + rng.sample(off_clients, 1):   # incompatible volume
        for k in range(3):
            add(eid, date(2026, 11, 5 + 6 * k), "WIRE_IN", exp[eid] * 1.4)
    for eid, country in zip(rng.sample(off_clients, 2), ["Iran", "Myanmar"]):  # high-risk country
        add(eid, date(2026, 10, rng.randint(5, 28)), "WIRE_OUT", rng.uniform(80_000, 400_000), country)

    # historical decision timestamps (about 78% inside SLA); recent requests are still in the queue
    decided = []
    for e in ent.itertuples():
        when = None
        if e.received_at.date() <= AS_OF - timedelta(days=3):
            when = e.received_at + timedelta(hours=SLA_HOURS[e.segment] * rng.lognormvariate(-0.35, 0.45))
            when = when.replace(second=0, microsecond=0)
            if when.date() > AS_OF:
                when = None
        decided.append(when)
    ent["decided_at"] = decided

    OUT.mkdir(exist_ok=True)
    ent.to_csv(OUT / "entities.csv", index=False)
    pd.DataFrame(ownership).to_csv(OUT / "ownership.csv", index=False)
    pd.DataFrame(documents).to_csv(OUT / "documents.csv", index=False)
    pd.DataFrame(watch).to_csv(OUT / "watchlist.csv", index=False)
    pd.DataFrame(media).to_csv(OUT / "adverse_media.csv", index=False)
    pd.DataFrame(tx).sort_values(["date", "txn_id"]).to_csv(OUT / "transactions.csv", index=False)

    print(f"entities={len(ent)} ownership={len(ownership)} documents={len(documents)} "
          f"watchlist={len(watch)} media={len(media)} transactions={len(tx)}")


if __name__ == "__main__":
    main()
