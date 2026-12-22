import sqlite3
from contextlib import contextmanager
from pathlib import Path


SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    product_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    market TEXT NOT NULL,
    source_name TEXT NOT NULL,
    source_url TEXT NOT NULL,
    merchant_name TEXT NOT NULL,
    merchant_url TEXT NOT NULL,
    official_site_url TEXT NOT NULL DEFAULT '',
    affiliate_program_url TEXT NOT NULL DEFAULT '',
    affiliate_url TEXT NOT NULL DEFAULT '',
    commission_source_url TEXT NOT NULL DEFAULT '',
    eligibility_conditions TEXT NOT NULL DEFAULT '',
    payment_terms TEXT NOT NULL DEFAULT '',
    accepted_countries TEXT NOT NULL DEFAULT '',
    partnership_status TEXT NOT NULL DEFAULT 'identified',
    observed_at TEXT NOT NULL,
    availability_status TEXT NOT NULL DEFAULT '',
    price_eur REAL,
    demand_score REAL,
    demand_evidence TEXT NOT NULL DEFAULT '',
    competition_score REAL,
    competition_evidence TEXT NOT NULL DEFAULT '',
    price_competitiveness_score REAL,
    price_competitiveness_evidence TEXT NOT NULL DEFAULT '',
    commission_rate REAL,
    commission_type TEXT NOT NULL DEFAULT 'unknown',
    commission_duration_months INTEGER,
    merchant_reliability_score REAL,
    merchant_reliability_evidence TEXT NOT NULL DEFAULT '',
    availability_score REAL,
    availability_evidence TEXT NOT NULL DEFAULT '',
    france_relevance_score REAL,
    france_relevance_evidence TEXT NOT NULL DEFAULT '',
    video_demo_score REAL,
    video_demo_evidence TEXT NOT NULL DEFAULT '',
    affiliation_authorized INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS trend_observations (
    observation_id TEXT PRIMARY KEY,
    trend TEXT NOT NULL,
    category TEXT NOT NULL,
    source_name TEXT NOT NULL,
    source_url TEXT NOT NULL,
    observed_at TEXT NOT NULL,
    evidence TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS social_drafts (
    draft_id TEXT PRIMARY KEY,
    channel TEXT NOT NULL,
    product_id TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft'
);
CREATE TABLE IF NOT EXISTS finance_records (
    record_id TEXT PRIMARY KEY,
    program TEXT NOT NULL,
    product_id TEXT NOT NULL,
    report_date TEXT NOT NULL,
    clicks INTEGER,
    conversions INTEGER,
    commissions_estimated_cents INTEGER,
    commissions_confirmed_cents INTEGER,
    commissions_paid_cents INTEGER,
    costs_cents INTEGER
);
"""


def connect(path="data/auto_ecommerce.sqlite3"):
    db_path = Path(path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.executescript(SCHEMA)
    existing = {row["name"] for row in connection.execute("PRAGMA table_info(products)")}
    migrations = {
        "competition_evidence": "TEXT NOT NULL DEFAULT ''",
        "price_competitiveness_evidence": "TEXT NOT NULL DEFAULT ''",
        "merchant_reliability_evidence": "TEXT NOT NULL DEFAULT ''",
        "availability_evidence": "TEXT NOT NULL DEFAULT ''",
        "france_relevance_evidence": "TEXT NOT NULL DEFAULT ''",
        "video_demo_evidence": "TEXT NOT NULL DEFAULT ''",
        "official_site_url": "TEXT NOT NULL DEFAULT ''",
        "affiliate_program_url": "TEXT NOT NULL DEFAULT ''",
        "affiliate_url": "TEXT NOT NULL DEFAULT ''",
        "commission_source_url": "TEXT NOT NULL DEFAULT ''",
        "eligibility_conditions": "TEXT NOT NULL DEFAULT ''",
        "payment_terms": "TEXT NOT NULL DEFAULT ''",
        "accepted_countries": "TEXT NOT NULL DEFAULT ''",
        "partnership_status": "TEXT NOT NULL DEFAULT 'identified'",
        "commission_type": "TEXT NOT NULL DEFAULT 'unknown'",
        "commission_duration_months": "INTEGER",
    }
    for column, definition in migrations.items():
        if column not in existing:
            connection.execute(f"ALTER TABLE products ADD COLUMN {column} {definition}")
    existing_finance = {row["name"] for row in connection.execute("PRAGMA table_info(finance_records)")}
    finance_migrations = {
        "conversions": "INTEGER",
        "commissions_estimated_cents": "INTEGER",
        "commissions_confirmed_cents": "INTEGER",
        "commissions_paid_cents": "INTEGER",
        "costs_cents": "INTEGER",
    }
    for column, definition in finance_migrations.items():
        if column not in existing_finance:
            connection.execute(f"ALTER TABLE finance_records ADD COLUMN {column} {definition}")
    return connection


@contextmanager
def transaction(connection):
    connection.execute("SAVEPOINT import_batch")
    try:
        yield
        connection.execute("RELEASE SAVEPOINT import_batch")
    except BaseException:
        connection.execute("ROLLBACK TO SAVEPOINT import_batch")
        connection.execute("RELEASE SAVEPOINT import_batch")
        raise
