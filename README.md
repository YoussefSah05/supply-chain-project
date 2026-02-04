# SUPPLY CHAIN PROJECT - Dashboard d'Analyse et Prévision de Ventes

Pour notre projet, nous avons pris contact avec un ingénieur en supply chain quantitative chez Lokad. Il nous a proposé de travailler sur deux workshops illustrant de manière fidèle la démarche suivie par un supply chain planner au sein de Lokad pour répondre aux besoins des clients en conseil.

Il nous a également mis à disposition des fichiers Excel contenant des données réelles issues d'une entreprise partenaire (probablement Celio, que nous préférons toutefois laisser anonyme par souci de confidentialité).

Vous trouverez ci-dessous la liste des workshops sur lesquels nous nous appuyons pour ce projet :

- **Workshop #2: Sales Analysis** (https://docs.lokad.com/gallery/workshop-sales-analysis/)
- **Workshop #4: Demand Forecasting** (https://docs.lokad.com/gallery/workshop-demand-forecasting/)

---

## Objectif du Projet

Ce projet a pour objectif de créer un dashboard interactif permettant d'analyser les performances de vente et de générer des prévisions de demande pour une entreprise de retail. L'application combine l'analyse descriptive (workshop #2) et la prévision quantitative (workshop #4) dans une interface unique et intuitive.

## Description du Projet

Ce projet de supply chain management propose une solution complète d'analyse et d'optimisation pour les entreprises de retail. Le développement s'est fait en deux phases :

**Phase 1 - Application Streamlit (Baseline)** : Nous avons d'abord développé une application Streamlit qui sert de prototype et de référence. Cette application permet de visualiser les données, analyser les performances de vente, générer des prévisions et explorer les flux logistiques de manière interactive.

**Phase 2 - Webapp Moderne** : Ensuite, nous avons développé une webapp plus puissante utilisant une architecture moderne avec FastAPI pour le backend et React pour le frontend. Cette architecture offre de meilleures performances, une meilleure scalabilité et une expérience utilisateur améliorée, tout en conservant toutes les fonctionnalités de l'application Streamlit de base.

L'application permet de gérer l'ensemble de la chaîne d'approvisionnement : de l'analyse des ventes à l'optimisation des stocks, en passant par la prévision de la demande, l'analyse des ruptures de stock et l'évaluation de la performance des fournisseurs.

Dans la webapp, les imports utilisateur alimentent une base **SQLite** (base locale).  Cela fournit une **source de vérité unique** partagée par toutes les routes de l’API, et prépare une future migration vers PostgreSQL.

## Fonctionnalités Principales

### 1. **Import et Validation des Données**
- Chargement de 4 fichiers TSV essentiels : Catalogue, SKU, Commandes et Ruptures de stock
- Validation automatique des colonnes requises
- Stockage sécurisé des données en session
- **Webapp : stockage du dataset actif dans une base SQLite**
- Possibilité de revenir au dataset initial embarqué (mode “embedded”)

### 2. **Dashboard Global (Workshop #2)**
- **KPI Clés** :
  - Chiffre d'affaires total
  - Nombre d'unités vendues
  - Nombre de commandes
  - Nombre de SKUs uniques
- **Analyse Temporelle** :
  - Visualisation des ventes par semaine ou par mois
  - Graphique interactif des tendances

### 3. **Classement des Articles**
- Top N des articles par chiffre d'affaires (configurable de 5 à 50)
- Détails complets : Référence, Catégorie, Marque, Fournisseur
- Mise en évidence de l'article n°1 avec ses caractéristiques

### 4. **Prévisions par SKU (Workshop #4)**
- Sélection intuitive de SKU avec informations détaillées
- Configuration de l'horizon de prévision (1 à 12 semaines)
- Visualisation claire avec distinction historique/prévision
- Prévision probabiliste avec intervalles de confiance (Monte Carlo)
- Support de la saisonnalité et lissage exponentiel

### 5. **Carte des Flux Logistiques**
- Visualisation 3D des flux entre fournisseurs et magasins
- Représentation des stocks en temps réel
- Filtrage par période et top N des flux les plus importants

### 6. **Analyse des Ruptures de Stock** 
- Analyse complète des ruptures de stock (fréquence, durée, SKUs affectés)
- Estimation de l'impact sur le revenu
- Identification des SKUs à risque
- Visualisation des tendances temporelles

### 7. **Optimisation de l'Inventaire**
- Calcul automatique du stock de sécurité basé sur l'incertitude des prévisions
- Recommandations de points de réapprovisionnement (ROP)
- Analyse ABC pour classifier les SKUs par valeur
- Calcul des jours d'inventaire (DOI)
- Alertes pour les stocks critiques

### 8. **Performance des Fournisseurs**
- Métriques de performance complètes (revenu, commandes, fiabilité)
- Analyse des délais d'approvisionnement
- Classement des fournisseurs par score global
- Identification des risques fournisseurs
- Indicateurs de fiabilité et de variabilité

## Installation et Configuration

### Prérequis
- Python >=3.8
- pip
- Node.js >=18 + npm (pour le frontend)
- Docker Desktop (optionnel, pour un lancement en un seul command)

#### Installer Docker (macOS)
1. Télécharger Docker Desktop (macOS) depuis le site officiel.
2. Ouvrir le `.dmg` et déplacer Docker dans Applications.
3. Lancer Docker Desktop et terminer l’installation.
4. Vérifier dans le terminal :
   ```bash
   docker --version
   docker compose version
   ```

#### Installer Docker (Windows)
1. Télécharger Docker Desktop (Windows) depuis le site officiel.
2. Lancer l’installer et accepter les options par défaut (WSL2 recommandé).
3. Démarrer Docker Desktop et terminer la configuration.
4. Vérifier dans PowerShell :
   ```powershell
   docker --version
   docker compose version
   ```

## Étapes d'installation

1. **Cloner le dépôt**
   ```bash
   git clone https://github.com/YoussefSah05/supply-chain-project.git
   cd supply-chain-project
   ```

2. **(Option Docker) Lancement rapide**
   ```bash
   cd Workshop
   docker compose up --build
   ```

3. **Installation manuelle (sans Docker)**
   Suivez les étapes ci-dessous.

4. **Installer les dépendances Python**
   ```bash
   cd Workshop
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   # Dépendances webapp (si non incluses dans requirements.txt)
   pip install fastapi uvicorn pydantic python-multipart
   ```

5. **Installer les dépendances frontend**
   ```bash
   cd src/webapp/frontend
   npm install
   ```

6. **(Optionnel) Installer les dépendances de test**
   ```bash
   cd Workshop
   pip install -r requirements-dev.txt
   ```

### Structure du Projet
```text
supply-chain-project/
├── README.md
└── Workshop/
    ├── docker/                     # Dockerfiles + config Nginx
    │   ├── Dockerfile.backend
    │   ├── Dockerfile.frontend
    │   └── nginx.conf
    ├── docker-compose.yml
    ├── files/                      # Données TSV
    │   ├── Catalog.tsv
    │   ├── SKU.tsv
    │   ├── Orders.tsv
    │   └── StockOuts.tsv
    ├── runtime/                    # Base SQLite locale (webapp)
    ├── src/
    │   ├── streamlit/              # Application Streamlit (baseline)
    │   │   └── app.py
    │   ├── data_loader.py          # Chargement et validation des données
    │   ├── analysis_service.py     # Services d'analyse (KPIs, ABC, etc.)
    │   ├── forecast_service.py     # Services de prévision
    │   └── webapp/                 # Webapp moderne (FastAPI + React)
    │       ├── backend/            # API FastAPI
    │       │   ├── state.py        # État de l'application (embedded vs overrides)
    │       │   ├── db_service.py   # Gestion SQLite (ingestion + chargement)
    │       │   ├── main.py
    │       │   └── routes/         # Routes API par domaine
    │       └── frontend/           # Interface React
    │           └── src/
    │               ├── pages/      # Pages de l'application
    │               └── components/ # Composants réutilisables
    ├── web/                        # Fichiers géographiques
    │   └── locations.json
    ├── tests/
    └── requirements.txt
```

## Lancement de l'application

### Application Streamlit (Baseline)

Depuis le dossier `Workshop/` :
  ```bash
  streamlit run src/streamlit/app.py
  ```

### Webapp Moderne (FastAPI + React)

**Backend (FastAPI)** :
  ```bash
  cd Workshop
  uvicorn src.webapp.backend.main:app --reload --port 8000
  ```

**Frontend (React)** :
  ```bash
  cd Workshop/src/webapp/frontend
  npm run dev
  ```

**Accès webapp** :
- UI: `http://localhost:5173`
- API: `http://localhost:8000`

### Webapp Moderne via Docker

Depuis le dossier `Workshop/` :
  ```bash
  docker compose up --build
  ```

**Accès webapp (Docker)** :
- UI: `http://localhost:8080`
- API: `http://localhost:8000`

**Arrêter Docker** :
  ```bash
  docker compose down
  ```

## Tests (Pytest)

Depuis le dossier `Workshop/` :
  ```bash
  pytest
  ```

## Données & Base SQLite (Webapp)

- Par défaut, la webapp démarre avec un dataset **embarqué** (“embedded”).
- Lorsqu’un utilisateur upload un fichier (ex. Orders), la table est **mise à jour** dans le dataset actif.
- Le dataset actif est stocké dans une **base SQLite locale** côté backend, ce qui garantit la cohérence des pages et des calculs.

> Objectif : une gestion de données plus fiable qu’un simple stockage “en mémoire”, tout en restant léger et facile à exécuter en local.
