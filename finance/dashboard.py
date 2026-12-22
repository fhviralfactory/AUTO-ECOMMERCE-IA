import html
from pathlib import Path

from agents.business import business_metrics
from finance.ledger import finance_report


LABELS = {
    "clicks": "Clics mesurés",
    "conversions": "Conversions connues",
    "commissions_estimated_cents": "Commissions estimées",
    "commissions_confirmed_cents": "Commissions confirmées",
    "commissions_paid_cents": "Commissions encaissées",
    "costs_cents": "Coûts déclarés",
}


def _display(metric, money=False):
    if metric["status"] == "unavailable":
        return "Non disponible"
    value = metric["value"]
    rendered = f"{value / 100:.2f} €" if money else str(value)
    if metric["status"] == "partial":
        return f"{rendered} (partiel; {metric['missing_rows']} ligne(s) sans donnée)"
    return rendered


def render_dashboard(db, output_path="data/private/finance-dashboard.html"):
    report = finance_report(db)
    business = business_metrics(db)
    cards = []
    cards.append(f"<tr><th>Programmes identifiés</th><td>{business['programs_identified']}</td></tr>")
    cards.append(f"<tr><th>Partenariats approuvés</th><td>{business['partnerships_approved']}</td></tr>")
    cards.append(f"<tr><th>Liens affiliés actifs</th><td>{business['active_affiliate_links']}</td></tr>")
    for key, label in LABELS.items():
        metric = report["metrics"][key]
        cards.append(f"<tr><th>{html.escape(label)}</th><td>{html.escape(_display(metric, key.endswith('_cents')))}</td></tr>")
    net = _display(report["net_cents"], money=True)
    recurring = report["confirmed_recurring_cents"]
    recurring_value = _display(recurring, money=True)
    document = f"""<!doctype html>
<html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Tableau financier local — TECH &amp; SMART LIFE</title>
<style>body{{font:16px system-ui;max-width:900px;margin:2rem auto;padding:0 1rem;color:#172033}}table{{border-collapse:collapse;width:100%}}td,th{{padding:.7rem;border-bottom:1px solid #ccd3df;text-align:left}}small{{color:#46536a}}</style>
<h1>Tableau financier — TECH &amp; SMART LIFE</h1>
<p>Données importées depuis les rapports fournis. Les champs absents ne sont pas assimilés à zéro.</p>
<table>{''.join(cards)}<tr><th>Résultat net encaissé moins coûts</th><td>{html.escape(net)}</td></tr>
<tr><th>Commissions confirmées — programmes récurrents</th><td>{html.escape(recurring_value)}</td></tr></table>
<p><small>{html.escape(recurring['label'])} Aucune projection de revenu n'est présentée.</small></p>
<p>Fichier local privé; ne pas publier avec le site.</p></html>"""
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(document, encoding="utf-8")
    return target
