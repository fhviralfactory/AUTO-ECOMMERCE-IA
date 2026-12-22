import csv
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from data.database import transaction

FINANCE_FIELDS = (
    "record_id", "program", "product_id", "report_date", "clicks", "conversions",
    "commissions_estimated_eur", "commissions_confirmed_eur",
    "commissions_paid_eur", "costs_eur",
)
AMOUNT_FIELDS = {
    "commissions_estimated_eur": "commissions_estimated_cents",
    "commissions_confirmed_eur": "commissions_confirmed_cents",
    "commissions_paid_eur": "commissions_paid_cents",
    "costs_eur": "costs_cents",
}


def _count(value, field):
    value = value.strip()
    if not value:
        return None
    try:
        count = int(value)
    except ValueError as exc:
        raise ValueError(f"{field}: entier invalide") from exc
    if count < 0:
        raise ValueError(f"{field}: valeur négative interdite")
    return count


def _cents(value, field):
    value = value.strip()
    if not value:
        return None
    try:
        amount = Decimal(value.replace(",", "."))
        if not amount.is_finite():
            raise ValueError(f"{field}: montant invalide")
        cents = amount * 100
    except InvalidOperation as exc:
        raise ValueError(f"{field}: montant invalide") from exc
    if cents != cents.to_integral_value():
        raise ValueError(f"{field}: maximum deux décimales")
    return int(cents)


def import_finance(csv_path, db):
    with transaction(db):
        return _import_finance(csv_path, db)


def _import_finance(csv_path, db):
    inserted = duplicates = 0
    with Path(csv_path).open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames or not set(FINANCE_FIELDS).issubset(reader.fieldnames):
            missing = sorted(set(FINANCE_FIELDS) - set(reader.fieldnames or []))
            raise ValueError(f"Colonnes finance manquantes: {', '.join(missing)}")
        for line, row in enumerate(reader, start=2):
            values = {key: (row.get(key) or "").strip() for key in FINANCE_FIELDS}
            try:
                for field in ("record_id", "program", "product_id", "report_date"):
                    if not values[field]:
                        raise ValueError(f"{field} requis")
                date.fromisoformat(values["report_date"])
                if not db.execute(
                    "SELECT 1 FROM products WHERE product_id=?", (values["product_id"],)
                ).fetchone():
                    raise ValueError(f"produit inconnu: {values['product_id']}")
                clicks = _count(values["clicks"], "clicks")
                conversions = _count(values["conversions"], "conversions")
                amounts = {
                    column: _cents(values[field], field)
                    for field, column in AMOUNT_FIELDS.items()
                }
                cursor = db.execute(
                    """INSERT OR IGNORE INTO finance_records
                    (record_id, program, product_id, report_date, clicks, conversions,
                     commissions_estimated_cents, commissions_confirmed_cents,
                     commissions_paid_cents, costs_cents)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        values["record_id"], values["program"], values["product_id"],
                        values["report_date"], clicks, conversions,
                        amounts["commissions_estimated_cents"],
                        amounts["commissions_confirmed_cents"],
                        amounts["commissions_paid_cents"], amounts["costs_cents"],
                    ),
                )
                if cursor.rowcount:
                    inserted += 1
                else:
                    duplicates += 1
            except ValueError as exc:
                raise ValueError(f"Ligne {line}: {exc}") from exc
    return {"inserted": inserted, "duplicates": duplicates}


def _metric(rows, field):
    values = [row[field] for row in rows if row[field] is not None]
    missing = len(rows) - len(values)
    if not values:
        return {"value": None, "status": "unavailable", "missing_rows": missing}
    return {
        "value": sum(values),
        "status": "partial" if missing else "available",
        "missing_rows": missing,
    }


def finance_report(db):
    rows = [dict(row) for row in db.execute(
        "SELECT * FROM finance_records ORDER BY report_date, record_id"
    )]
    metrics = {
        "clicks": _metric(rows, "clicks"),
        "conversions": _metric(rows, "conversions"),
        "commissions_estimated_cents": _metric(rows, "commissions_estimated_cents"),
        "commissions_confirmed_cents": _metric(rows, "commissions_confirmed_cents"),
        "commissions_paid_cents": _metric(rows, "commissions_paid_cents"),
        "costs_cents": _metric(rows, "costs_cents"),
    }
    if (metrics["commissions_paid_cents"]["status"] == "available"
            and metrics["costs_cents"]["status"] == "available"):
        net = {
            "value": metrics["commissions_paid_cents"]["value"] - metrics["costs_cents"]["value"],
            "status": "available",
            "missing_rows": 0,
        }
    else:
        net = {"value": None, "status": "unavailable", "missing_rows": None}

    recurring_records = []
    product_types = {
        row["product_id"]: row["commission_type"]
        for row in db.execute("SELECT product_id, commission_type FROM products")
    }
    for row in rows:
        if product_types.get(row["product_id"]) == "recurring":
            recurring_records.append(row)
    recurring_metric = _metric(recurring_records, "commissions_confirmed_cents")
    recurring = {
        **recurring_metric,
        "records": len(recurring_records),
        "label": "Commissions confirmées déclarées pour des programmes récurrents; pas une projection de revenu périodique.",
    }
    return {
        "record_count": len(rows),
        "metrics": metrics,
        "net_cents": net,
        "confirmed_recurring_cents": recurring,
        "history": rows,
    }
