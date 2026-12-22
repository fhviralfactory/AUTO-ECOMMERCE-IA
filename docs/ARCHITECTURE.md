# Architecture TECH & SMART LIFE

## Frontière fonctionnelle

Le dépôt est une application locale de préparation et de publication statique. Il ne traite aucun paiement, aucune inscription partenaire réelle et aucune publication sociale automatique.

Les données sont importées depuis des fichiers CSV vérifiés puis conservées dans SQLite. Les exports JSON ne contiennent que les produits importés et les métriques calculables. Les sorties marketing sont des brouillons.

## Modules

- `catalog` importe les programmes IA, valide les URLs, dédupque les sources et exporte le catalogue.
- `agents/trends` historise uniquement des observations CSV sourcées.
- `agents/business` calcule un score éditorial pondéré à données disponibles.
- `agents/links` valide la syntaxe puis, optionnellement, interroge les URLs par requêtes HEAD limitées.
- `agents/social` crée une file locale avec prévention des doublons.
- `marketing` génère des articles, comparatifs, scripts, calendriers et exports sociaux.
- `marketing/video` rend une diaporama FFmpeg à partir de médias déjà autorisés.
- `finance` importe les rapports en centimes et sépare chaque type de métrique financière.
- `web` construit une vitrine HTML/CSS/JavaScript statique.

## Sécurité

- aucune donnée de compte n’est nécessaire au fonctionnement local;
- aucun secret ne doit être ajouté aux imports, exports ou journaux;
- les liens affiliés sont exportés uniquement après approbation du partenaire;
- les URLs doivent être HTTPS pour les sources officielles, programmes et liens commerciaux;
- les mots de passe intégrés aux URLs sont refusés;
- les imports sont transactionnels afin d’éviter les catalogues partiels;
- les médias vidéo exigent une confirmation explicite des droits.

## Données publiques

Le catalogue JSON exporté peut afficher les informations publiques vérifiées. Les tableaux financiers, brouillons internes, queue sociale et SQLite restent hors du dossier public.
