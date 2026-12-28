"""Ultimate beneficial owner (UBO) identification through multi-layer ownership chains.

Effective ownership = product of percentages along each path, summed across paths.
Example: Person A owns 60% of HoldCo, HoldCo owns 50% of the client -> A holds 30% indirectly.
"""
from collections import defaultdict

import pandas as pd

from src.config import UBO_THRESHOLD_PCT


def _owners_index(ownership: pd.DataFrame) -> dict:
    index = defaultdict(list)
    for r in ownership.itertuples():
        index[r.owned_id].append(r)
    return index


def effective_ownership(target_id: str, index: dict) -> tuple:
    """Return ({person_id: {name, pct, layers}}, max_layers)."""
    persons = {}
    max_layers = 0

    def walk(node, factor, depth, path):
        nonlocal max_layers
        for r in index.get(node, []):
            share = factor * r.pct / 100.0
            max_layers = max(max_layers, depth)
            if r.owner_type == "PERSON":
                acc = persons.setdefault(r.owner_id, {"name": r.owner_name, "pct": 0.0, "layers": 0})
                acc["pct"] += share * 100.0
                acc["layers"] = max(acc["layers"], depth)
            elif r.owner_id not in path:  # guard against circular ownership
                walk(r.owner_id, share, depth + 1, path | {r.owner_id})

    walk(target_id, 1.0, 1, {target_id})
    return persons, max_layers


def build_register(entities: pd.DataFrame, ownership: pd.DataFrame, threshold: float = UBO_THRESHOLD_PCT):
    """Build the UBO register (one row per person per entity) and a summary per entity."""
    index = _owners_index(ownership)
    rows, summary = [], []
    for e in entities.itertuples():
        persons, layers = effective_ownership(e.entity_id, index)
        identified = sum(p["pct"] for p in persons.values())
        ubos = [pid for pid, p in persons.items() if p["pct"] >= threshold - 1e-9]
        for pid, p in persons.items():
            rows.append({
                "entity_id": e.entity_id,
                "person_id": pid,
                "person_name": p["name"],
                "effective_pct": round(p["pct"], 2),
                "layers": p["layers"],
                "is_ubo": pid in ubos,
            })
        flags = []
        if identified < 99.99:
            flags.append(f"OWNERSHIP_NOT_FULLY_IDENTIFIED ({identified:.1f}%)")
        if not ubos:
            flags.append("NO_UBO_ABOVE_25PCT: identify senior managing official / control person")
        summary.append({
            "entity_id": e.entity_id,
            "layers": layers,
            "identified_pct": round(identified, 2),
            "ubo_count": len(ubos),
            "ubo_flags": "; ".join(flags),
        })
    return pd.DataFrame(rows), pd.DataFrame(summary)
