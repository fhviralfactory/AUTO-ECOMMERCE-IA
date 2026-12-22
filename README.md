# AUTO E-COMMERCE IA

Première plateforme locale d’affiliation automatisée pour **TECH & SMART LIFE**, spécialisée dans les logiciels d’intelligence artificielle.

**Budget initial : 0 € · Marché : France · État : développement et recette locale**

> Aucun revenu, vente, commission, prix ou avis n’est inventé. Les données commerciales proviennent uniquement d’imports CSV vérifiés par l’opérateur. Les liens affiliés restent inactifs jusqu’à approbation du partenariat et autorisation explicite.

## Univers

1. **Intelligence artificielle** — priorité de lancement : IA vidéo, IA image, IA audio, IA rédaction, automatisation, productivité et développement.
2. Énergie et économies — univers ultérieur.
3. Maison intelligente — univers ultérieur.

Les univers énergie et maison intelligente ne sont pas dispersés dans le lancement.

## Architecture

```text
agents/          tendances, classement commercial, liens et canaux sociaux
catalog/         import, validation, déduplication et export du catalogue
data/templates/  modèles CSV vérifiés
data/inbox/      entrées CSV locales non suivies par Git
finance/         import des rapports et tableau de bord privé
marketing/       brouillons SEO, comparatifs, vidéo, social et calendrier
social/          préparation et export des files de publication
web/static/      vitrine statique TECH & SMART LIFE
tests/           tests unitaires et d’intégration
.github/workflows/ automatisations GitHub Actions
docs/            architecture, recette et connexions externes
app.py           interface locale en ligne de commande
```

SQLite conserve les données locales. Les exports JSON alimentent le site statique. Aucun paiement ni tunnel de paiement n’est créé.

## Installation

Prérequis : Python 3.10 ou supérieur. Le projet ne nécessite aucune dépendance Python tierce.

```bash
python -m unittest discover -s tests -v
python app.py --help
python app.py init
python app.py pipeline
python app.py build-site --output build/site
```

Le pipeline lit uniquement les CSV présents dans `data/inbox/`. Il ne consulte pas un service commercial automatiquement et ne publie pas.

## Import du catalogue

Copiez le modèle `data/templates/programs.csv` vers `data/inbox/programs.csv`, puis renseignez uniquement des données vérifiables.

Chaque programme doit fournir, au minimum :

- identifiant stable, nom, catégorie IA autorisée;
- site officiel et source des informations;
- pays, marché France, date de vérification;
- prix uniquement lorsqu’il est vérifié;
- commission uniquement avec sa source officielle;
- type de commission, durée éventuelle et conditions;
- preuves pour chaque critère de score.

Le lien affilié n’est exporté vers le site que si le partenariat est `approved`, l’autorisation est `yes`, et l’URL affiliée est une URL HTTPS valide.

Commandes :

```bash
python app.py import-products --csv data/inbox/programs.csv
python app.py rank --output data/private/ranking.json
python app.py check-links
python app.py check-links --online
python app.py build-site
```

Le premier import peut être vide : le site doit rester vide ou afficher clairement qu’il n’y a aucune donnée importée.

## Classement explicable

Le score combine :

- demande observable;
- concurrence;
- compétitivité du prix;
- fiabilité du marchand;
- disponibilité;
- pertinence pour la France;
- potentiel de démonstration;
- couverture des données.

La commission n’influence pas le score. Chaque critère doit porter une preuve, une date d’observation et une source. Les données absentes sont omises, pas assimilées à zéro. Le résultat reste indicatif et ne garantit aucun revenu.

## Marketing et réseaux sociaux

```bash
python app.py draft-marketing
python app.py editorial-calendar --days 28
python app.py queue-social --output data/private/social-queue.csv
```

Les sorties sont des brouillons. TikTok, Instagram Reels, Facebook Reels et YouTube Shorts restent désactivés sans intégration API officielle, consentement, droits sur les médias et validation humaine.

Le module vidéo utilise FFmpeg lorsque celui-ci est installé et exige une confirmation explicite des droits pour chaque média. Aucun téléchargement ni réutilisation de contenu commercial n’est effectué automatiquement.

## Tableau financier

Importez un rapport fourni par un programme avec `data/templates/finance.csv` :

```bash
python app.py import-finance --csv data/inbox/finance.csv
python app.py finance-dashboard
python app.py business-report
```

Les montants sont conservés en centimes. La plateforme distingue :

- clics mesurés;
- conversions connues;
- commissions estimées;
- commissions confirmées;
- commissions encaissées;
- coûts;
- résultat net réellement calculable;
- commissions récurrentes confirmées.

Les métriques absentes restent « Non disponible ». Les totaux récurrents ne sont jamais présentés comme une projection de revenu.

## Automatisations GitHub Actions

Les workflows sont prévus pour les mises à jour locales, le catalogue, les liens, les rapports et les tests. Ils doivent être exécutés manuellement ou planifiés à faible fréquence.

- aucun workflow commercial n’est activé implicitement;
- aucune publication sociale n’est déclenchée;
- aucune dépense ou action payante n’est autorisée;
- les secrets ne sont jamais écrits dans les logs;
- les permissions par défaut des workflows doivent être minimisées;
- les limites de consommation et les dates de révision doivent être maintenues.

## Tests et recette

```bash
python -m unittest discover -s tests -v
python -m compileall -q agents catalog data finance marketing web app.py tests
```

Les tests vérifient l’import, la déduplication, les liens, les preuves de classement, les données absentes, les brouillons, les flux sociaux, les montants financiers, le site vide, les permissions affiliées et les droits vidéo.

Le rapport de recette détaillé est dans `docs/RECETTE.md`.

## État des connexions externes

Connecté localement :

- base SQLite;
- imports CSV;
- génération HTML/JSON/CSS/JavaScript;
- liens HTTP syntaxiques;
- validation HEAD optionnelle;
- génération locale de brouillons;
- rendu vidéo libre via FFmpeg si installé.

Non connecté ou non autorisé :

- API officielle d’un programme d’affiliation;
- comptes partenaires réels;
- liens d’affiliation approuvés;
- comptes TikTok/Instagram/Facebook/YouTube;
- publication automatique;
- analytics réel;
- paiements et commissions réels;
- GitHub Pages;
- domaine ou hébergement commercial.

GitHub Pages et les APIs sociales peuvent être configurés plus tard uniquement après création des comptes et autorisations nécessaires.
