"""Name screening against restrictive lists (sanctions, PEP, internal) and adverse media.

Names are normalised (accents, punctuation and legal suffixes removed) and compared with a
fuzzy score that also handles reversed word order, so 'Joao Guimaraes' matches 'GUIMARÃES, João'.
"""
import re
import unicodedata
from difflib import SequenceMatcher

import pandas as pd

from src.config import POTENTIAL_MATCH, STRONG_MATCH

LEGAL_SUFFIXES = {
    "ltda", "sa", "s", "a", "eireli", "me", "epp", "llc", "ltd", "limited", "inc", "corp",
    "corporation", "co", "company", "cia", "plc", "lp",
}


def normalize(name: str) -> str:
    text = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode("ascii")
    tokens = re.sub(r"[^a-z0-9 ]", " ", text.lower()).split()
    return " ".join(t for t in tokens if t not in LEGAL_SUFFIXES)


def similarity(a: str, b: str) -> float:
    na, nb = normalize(a), normalize(b)
    if not na or not nb:
        return 0.0
    direct = SequenceMatcher(None, na, nb).ratio()
    token_sorted = SequenceMatcher(None, " ".join(sorted(na.split())), " ".join(sorted(nb.split()))).ratio()
    return round(max(direct, token_sorted), 3)


def screen(subjects: pd.DataFrame, watchlist: pd.DataFrame) -> pd.DataFrame:
    """subjects: entity_id, subject_id, subject_name, role. Returns one row per hit."""
    hits = []
    for s in subjects.itertuples():
        for w in watchlist.itertuples():
            score = similarity(s.subject_name, w.name)
            if score >= POTENTIAL_MATCH:
                hits.append({
                    "entity_id": s.entity_id,
                    "subject_id": s.subject_id,
                    "subject_name": s.subject_name,
                    "role": s.role,
                    "list_name": w.list_name,
                    "matched_name": w.name,
                    "score": score,
                    "strength": "STRONG" if score >= STRONG_MATCH else "POTENTIAL",
                })
    return pd.DataFrame(hits, columns=["entity_id", "subject_id", "subject_name", "role",
                                       "list_name", "matched_name", "score", "strength"])


def adverse_media(subjects: pd.DataFrame, media: pd.DataFrame) -> pd.DataFrame:
    """Negative news check: same fuzzy logic, strong matches only."""
    hits = []
    for s in subjects.itertuples():
        for m in media.itertuples():
            score = similarity(s.subject_name, m.name)
            if score >= STRONG_MATCH:
                hits.append({
                    "entity_id": s.entity_id,
                    "subject_id": s.subject_id,
                    "subject_name": s.subject_name,
                    "role": s.role,
                    "topic": m.topic,
                    "source": m.source,
                    "published_on": m.published_on,
                    "score": score,
                })
    return pd.DataFrame(hits, columns=["entity_id", "subject_id", "subject_name", "role",
                                       "topic", "source", "published_on", "score"])
