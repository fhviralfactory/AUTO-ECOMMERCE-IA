import csv
import hashlib
from datetime import date
from pathlib import Path

from catalog.catalog import valid_url
from data.database import transaction


TREND_FIELDS = ("trend", "category", "source_name", "source_url", "observed_at", "evidence")


def import_trends(csv_path, db):
    with transaction(db):
        return _import_trends(csv_path, db)


def _import_trends(csv_path, db):
    added = duplicates = 0
    with Path(csv_path).open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames or not set(TREND_FIELDS).issubset(reader.fieldnames):
            missing = sorted(set(TREND_FIELDS) - set(reader.fieldnames or []))
            raise ValueError(f"Colonnes tendances manquantes: {', '.join(missing)}")
        for line, row in enumerate(reader, start=2):
            fields = {key: (row.get(key) or "").strip() for key in TREND_FIELDS}
            if not all(fields.values()):
                raise ValueError(f"Ligne {line}: toutes les colonnes sont requises")
            if not valid_url(fields["source_url"]):
                raise ValueError(f"Ligne {line}: source_url HTTP(S) invalide")
            try:
                date.fromisoformat(fields["observed_at"])
            except ValueError as exc:
                raise ValueError(f"Ligne {line}: observed_at doit être YYYY-MM-DD") from exc
            identity = "|".join(fields[key].casefold() for key in (
                "trend", "category", "source_url", "observed_at",
            ))
            observation_id = hashlib.sha256(identity.encode()).hexdigest()
            cursor = db.execute(
                """INSERT OR IGNORE INTO trend_observations
                (observation_id, trend, category, source_name, source_url, observed_at, evidence)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (observation_id, *[fields[key] for key in TREND_FIELDS]),
            )
            if cursor.rowcount:
                added += 1
            else:
                duplicates += 1
    return {"added": added, "duplicates": duplicates}


def trend_history(db):
    return [dict(row) for row in db.execute(
        "SELECT * FROM trend_observations ORDER BY observed_at DESC, trend"
    )]
