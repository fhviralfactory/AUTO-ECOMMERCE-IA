import argparse
import json
from datetime import date
from pathlib import Path

from agents.business import business_metrics, rank_report, stale_programs
from agents.links import verify_links
from agents.social import export_queue, queue_product_drafts
from agents.trends import import_trends, trend_history
from catalog.catalog import export_products, import_products
from data.database import connect
from finance.dashboard import render_dashboard
from finance.ledger import finance_report, import_finance
from marketing.calendar import generate_calendar
from marketing.drafts import generate_drafts
from web.build import build_site


def _write_json(path, payload):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def _parser():
    parser = argparse.ArgumentParser(
        description="Outils locaux TECH & SMART LIFE; aucune connexion commerciale automatique."
    )
    parser.add_argument("--db", default="data/auto_ecommerce.sqlite3", help="Chemin de la base SQLite locale")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("init", help="Initialiser la base SQLite")
    product_import = commands.add_parser("import-products", help="Importer les programmes depuis un CSV vérifié")
    product_import.add_argument("--csv", required=True)
    trend_import = commands.add_parser("import-trends", help="Importer des observations de tendance sourcées")
    trend_import.add_argument("--csv", required=True)
    finance_import = commands.add_parser("import-finance", help="Importer un rapport d'affiliation CSV")
    finance_import.add_argument("--csv", required=True)

    ranking = commands.add_parser("rank", help="Classer les programmes sur les critères éditoriaux")
    ranking.add_argument("--output", default="data/private/ranking.json")
    build = commands.add_parser("build-site", help="Générer le site statique, sans le publier")
    build.add_argument("--output", default="build/site")
    drafts = commands.add_parser("draft-marketing", help="Générer des brouillons de contenu")
    drafts.add_argument("--output", default="data/private/marketing-drafts.json")
    calendar = commands.add_parser("editorial-calendar", help="Créer un calendrier indicatif de brouillons")
    calendar.add_argument("--output", default="data/private/editorial-calendar.json")
    calendar.add_argument("--days", type=int, default=28)
    queue = commands.add_parser("queue-social", help="Préparer des brouillons sociaux non publiés")
    queue.add_argument("--output", default="data/private/social-queue.csv")
    dashboard = commands.add_parser("finance-dashboard", help="Générer le tableau de bord financier local privé")
    dashboard.add_argument("--output", default="data/private/finance-dashboard.html")
    report = commands.add_parser("business-report", help="Générer un rapport local de suivi")
    report.add_argument("--output", default="data/private/business-report.json")
    links = commands.add_parser("check-links", help="Vérifier les URL importées (pas de crawl)")
    links.add_argument("--online", action="store_true", help="Effectuer une requête HEAD limitée sur chaque URL")
    pipeline = commands.add_parser("pipeline", help="Exécuter le pipeline local sans publication")
    pipeline.add_argument("--site-output", default="build/site")
    pipeline.add_argument("--report-output", default="data/private/business-report.json")
    return parser


def _run(args):
    db = connect(args.db)
    if args.command == "init":
        print("Base SQLite initialisée.")
    elif args.command == "import-products":
        print(json.dumps(import_products(args.csv, db), ensure_ascii=False))
    elif args.command == "import-trends":
        print(json.dumps(import_trends(args.csv, db), ensure_ascii=False))
    elif args.command == "import-finance":
        print(json.dumps(import_finance(args.csv, db), ensure_ascii=False))
    elif args.command == "rank":
        target = _write_json(args.output, rank_report(db))
        print(f"Classement enregistré: {target}")
    elif args.command == "build-site":
        print(json.dumps(build_site(db, args.output), ensure_ascii=False))
    elif args.command == "draft-marketing":
        print(f"{generate_drafts(db, args.output)} brouillon(s) généré(s); validation humaine requise.")
    elif args.command == "editorial-calendar":
        print(f"{generate_calendar(db, args.output, days=args.days)} entrée(s) proposée(s); aucune publication planifiée.")
    elif args.command == "queue-social":
        queued = queue_product_drafts(db)
        exported = export_queue(db, args.output)
        print(f"{queued} brouillon(s) ajouté(s); {exported} brouillon(s) exporté(s), sans publication.")
    elif args.command == "finance-dashboard":
        print(f"Tableau de bord local créé: {render_dashboard(db, args.output)}")
    elif args.command == "business-report":
        report = {
            "generated_at": date.today().isoformat(),
            "business": business_metrics(db),
            "stale_programs_over_30_days": stale_programs(db),
            "trends": trend_history(db),
            "finance": finance_report(db),
            "notice": "Données réelles importées uniquement; métriques absentes non assimilées à zéro.",
        }
        print(f"Rapport privé créé: {_write_json(args.output, report)}")
    elif args.command == "check-links":
        result = verify_links(db, online=args.online)
        print(json.dumps({"online": args.online, "checked": len(result), "links": result},
                         ensure_ascii=False, indent=2))
        if any(item["status"] in ("invalid_url", "http_error", "unreachable") for item in result):
            return 1
    elif args.command == "pipeline":
        products_csv = Path("data/inbox/programs.csv")
        trends_csv = Path("data/inbox/trends.csv")
        finance_csv = Path("data/inbox/finance.csv")
        if products_csv.is_file():
            print("Import programmes:", import_products(products_csv, db))
        if trends_csv.is_file():
            print("Import tendances:", import_trends(trends_csv, db))
        if finance_csv.is_file():
            print("Import finance:", import_finance(finance_csv, db))
        verify_links(db)
        generate_drafts(db, "data/private/marketing-drafts.json")
        generate_calendar(db, "data/private/editorial-calendar.json")
        queue_product_drafts(db)
        print(json.dumps(build_site(db, args.site_output), ensure_ascii=False))
        payload = {
            "generated_at": date.today().isoformat(),
            "business": business_metrics(db),
            "stale_programs_over_30_days": stale_programs(db),
            "finance": finance_report(db),
            "links": verify_links(db),
        }
        print(f"Rapport privé créé: {_write_json(args.report_output, payload)}")
    db.close()
    return 0


def main():
    args = _parser().parse_args()
    try:
        return _run(args)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Erreur: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
