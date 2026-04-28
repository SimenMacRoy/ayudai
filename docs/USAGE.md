# AyudAI — Guide d'utilisation

> **TL;DR** — Tu télécharges un fichier (CSV / XLSX), AyudAI calcule les
> métriques qui comptent, te liste les **actions concrètes** à mener, te
> **prévient** quand un seuil est franchi, et te laisse **discuter avec
> ton rapport** en langage naturel. Le tout en français ou en anglais,
> sans jamais inventer un chiffre.

---

## Sommaire

1. [Démarrage rapide (dev local)](#1--démarrage-rapide-dev-local)
2. [Tour d'horizon de l'app](#2--tour-dhorizon-de-lapp)
3. [Workflow type — du fichier au plan d'action](#3--workflow-type--du-fichier-au-plan-daction)
4. [Phase 1 — Le rapport qui fait agir](#4--phase-1--le-rapport-qui-fait-agir)
5. [Phase 2 — Templates métiers + Alertes proactives](#5--phase-2--templates-métiers--alertes-proactives)
6. [Phase 3 — Demande à ton rapport](#6--phase-3--demande-à-ton-rapport)
7. [Planifications (envois automatiques)](#7--planifications-envois-automatiques)
8. [API REST de référence](#8--api-rest-de-référence)
9. [FAQ & dépannage](#9--faq--dépannage)

---

## 1 · Démarrage rapide (dev local)

> Mode **dev-lite** : SQLite, pas de Docker requis, dispatcher inline.
> Idéal pour développer / démontrer. Pour la prod, voir `infra/docker-compose.yml`.

### Pré-requis

- **Python 3.11** (3.12+ posent encore souci à `weasyprint` sur Windows)
- **Node.js 18+**

### Backend

```powershell
# Depuis la racine du projet
cd backend
.\.venv\Scripts\python.exe dev_run.py
# -> http://127.0.0.1:8000
```

Health check : `GET http://127.0.0.1:8000/health` → `{"status":"ok"}`

### Frontend

```powershell
cd frontend
npm install        # 1ère fois uniquement
npm run dev
# -> http://localhost:3000
```

### Compte de démo

Créé automatiquement par les smoke tests :
- **Email** : `test@ayudai.dev`
- **Mot de passe** : `supersecret123`

> ⚠️ Le DB SQLite (`backend/ayudai_dev.db`) est recréée à chaque ajout de
> colonne. Si tu vois `401 Unauthorized` au login après une mise à jour
> du modèle, refais `signup` ou relance un smoke test.

---

## 2 · Tour d'horizon de l'app

| Page          | Route        | À quoi ça sert                                                |
|---------------|--------------|---------------------------------------------------------------|
| Accueil       | `/`          | Landing publique                                              |
| Tableau de bord | `/dashboard` | Vue synthétique des derniers rapports                       |
| Données       | `/uploads`   | Uploader un CSV/XLSX, lancer un rapport (avec **profil**)     |
| Rapports      | `/reports`   | Liste paginée                                                 |
| Détail rapport| `/reports/[id]` | Actions, alertes déclenchées, **chat « Demande à ton rapport »** |
| Planifications| `/schedules` | Envois récurrents par e-mail (cron)                           |
| Alertes       | `/alerts`    | Règles proactives sur seuils                                  |

**Langue** : bouton EN/FR en haut à droite (mémorisé dans `localStorage`).

---

## 3 · Workflow type — du fichier au plan d'action

```
1. /uploads      → drag-and-drop d'un CSV
2. « Generate »  → choix d'un PROFIL (auto / finance / ops / management)
3. /reports/:id  → actions priorisées, preuves, alertes éventuelles
4. Chat          → « Pourquoi le CA a baissé ? » → réponse ancrée
5. (option) /schedules ou /alerts → automatiser
```

Le pipeline backend, à chaque rapport :

```
CSV → metrics_service (sums, deltas, top, time-series)
    → insights_service (actions priorisées + preuves) ← profil
    → ai_service (résumé exécutif, fallback déterministe si pas d'OpenAI)
    → alert_service (règles → e-mails)
    → pdf_service (rendu HTML+WeasyPrint)
```

---

## 4 · Phase 1 — Le rapport qui fait agir

Chaque rapport produit une **liste d'actions** (`ai_summary_json.actions`),
chacune avec :

- **`severity`** : `critical` · `warn` · `info`
- **`title`** : verbe d'action ("Réagir à la chute de revenue")
- **`why`** : phrase humaine déterministe
- **`evidence`** : objet structuré
  ```json
  {
    "comparison": "vs_previous_report",
    "columns": ["revenue"],
    "metric": "sum",
    "value": 25000,
    "previous": 31300,
    "delta_pct": -20.1
  }
  ```

Côté UI :

- Composant **`ActionsBoard`** affiche cartes triées par sévérité
- Bouton **« Pourquoi ? »** révèle l'`evidence` (traçabilité totale)

> 🛡 **Garantie** : aucun chiffre du rapport n'est inventé par l'IA.
> Tout sort de pandas → SQLAlchemy → JSON. L'IA ne fait que
> **reformuler**.

---

## 5 · Phase 2 — Templates métiers + Alertes proactives

### 5.1 — Templates métiers (`profile`)

Au moment de générer un rapport, choisis un profil :

| Profil       | Seuils Δ% (stable / warn / critique) | Ton du résumé        |
|--------------|--------------------------------------|----------------------|
| `auto`       | ±5 / ≥10 / ≥25                       | équilibré            |
| `finance`    | ±2 / ≥5  / ≥15                       | rigoureux, KPI       |
| `ops`        | ±10 / ≥20 / ≥40                      | opérationnel, terrain|
| `management` | ±5 / ≥15 / ≥30                       | exécutif, synthétique|

Le profil change **les seuils déterministes** (donc ce qui devient `critical`)
et le **ton** du résumé IA. Le profil utilisé est conservé sur le rapport
(badge dans le header).

API : `GET /api/v1/reports/profiles` → liste localisée FR/EN avec descriptions.

### 5.2 — Alertes proactives

Page `/alerts`. Une **règle d'alerte** = `(dataset, colonne, métrique, opérateur, seuil, destinataires)`.

**Métriques disponibles** :
- `sum`, `mean`, `median`, `min`, `max`
- `row_count` (n'utilise pas la colonne)
- `delta_pct` (variation vs rapport précédent)

**Opérateurs** :
- Absolus : `gt`, `gte`, `lt`, `lte`
- Δ% : `delta_gt`, `delta_lt`, `delta_abs_gt`

**Quand ça se déclenche**, à chaque rapport sur le dataset lié :
1. La règle est évaluée contre `metrics_json`
2. Si elle matche → e-mail court envoyé aux destinataires (sans le PDF, juste l'alerte)
3. La liste des alertes déclenchées est persistée dans `ai_summary_json.triggered_alerts`
4. Affichage **bandeau ambre** sur la page rapport

**Exemple** : "Reçois un e-mail dès que `sum(revenue)` chute de plus de 10 %"
→ règle `column=revenue, metric=delta_pct, operator=delta_lt, threshold=-10`.

---

## 6 · Phase 3 — Demande à ton rapport

Sous chaque rapport, un panneau **chat** (`AskPanel`).
Tape une question en français ou anglais, obtiens une réponse **immédiate**,
**sans facture OpenAI** quand l'intention est reconnue.

### Intentions reconnues (déterministes)

| Tu écris…                          | Intent       | Réponse depuis            |
|-----------------------------------|--------------|---------------------------|
| "How many rows?" / "combien de lignes ?" | `row_count`  | `metrics.row_count`       |
| "max units_sold ?"                 | `max`        | `numeric_summary[col][max]` |
| "moyenne revenue"                  | `mean`       | `numeric_summary[col][mean]` |
| "somme du CA" / "total revenue"    | `sum`        | `numeric_summary[col][sum]` |
| "top region" / "best product"      | `top`        | `top_categories[col]`     |
| "pourquoi ?" / "why?"              | `why`        | top action de Phase 1     |
| "évolution de X" / "X vs precedent"| `delta`      | `deltas[col]`             |

Si rien ne matche **et** qu'`OPENAI_API_KEY` est configurée, l'IA prend
le relais en mode **sandboxé** (elle ne voit que `metrics_json` +
`ai_summary_json`, jamais les données brutes).

Sinon, message de fallback qui te liste les colonnes disponibles et te
suggère des reformulations.

**Historique** : chaque Q/A est persistée dans `report_questions` et
rechargée à l'ouverture du rapport.

**Trace UI** : sous chaque réponse, badge `from metrics` ou `AI assist`
+ horodatage.

---

## 7 · Planifications (envois automatiques)

Page `/schedules`. Une planification = `(dataset, nom, cron, destinataires)`.

- Format **cron classique** : `0 8 * * MON` = chaque lundi à 8 h
- À chaque tick : nouveau rapport généré + PDF + envoi e-mail
- **Bouton actif/pause** sans suppression
- **`next_run_at`** affiché en clair en local

---

## 8 · API REST de référence

Base : `http://127.0.0.1:8000/api/v1`. Auth : Bearer JWT (header
`Authorization: Bearer <access_token>`).

### Auth
| Méthode | Route               | Body                              |
|---------|---------------------|-----------------------------------|
| POST    | `/auth/signup`      | `email, password, full_name, organization_name` |
| POST    | `/auth/login`       | `email, password`                 |
| POST    | `/auth/refresh`     | `refresh_token`                   |
| GET     | `/auth/me`          | —                                 |

### Datasets
| Méthode | Route                  | Notes                          |
|---------|------------------------|--------------------------------|
| POST    | `/datasets` (multipart)| Upload CSV/XLSX                |
| GET     | `/datasets`            | Liste pour l'organisation      |
| DELETE  | `/datasets/{id}`       |                                |

### Reports
| Méthode | Route                       | Body / notes                                     |
|---------|-----------------------------|--------------------------------------------------|
| GET     | `/reports/profiles`         | Liste des profils                                |
| POST    | `/reports`                  | `{ dataset_id, title, profile? }` → 202 Accepted |
| GET     | `/reports`                  | Liste                                            |
| GET     | `/reports/{id}`             | Détail (poll jusqu'à `status=completed`)         |
| GET     | `/reports/{id}/pdf`         | PDF (auth requise)                               |
| POST    | `/reports/{id}/ask`         | `{ question }` → réponse + persistance           |
| GET     | `/reports/{id}/questions`   | Historique chat                                  |

### Alerts
| Méthode | Route                | Body                                                      |
|---------|----------------------|-----------------------------------------------------------|
| GET     | `/alerts`            | —                                                         |
| POST    | `/alerts`            | `{ dataset_id, name, column, metric, operator, threshold, recipients[] }` |
| PATCH   | `/alerts/{id}`       | Champs partiels (toggle `active`, etc.)                   |
| DELETE  | `/alerts/{id}`       |                                                           |

### Schedules
| Méthode | Route                  |
|---------|------------------------|
| GET / POST / PATCH / DELETE | `/schedules[/id]` |

---

## 9 · FAQ & dépannage

### « 401 Unauthorized au login alors que je l'avais fait hier »
La DB SQLite a été réinitialisée (modification de schéma). Refais
`/signup` ou utilise le compte de smoke test.

### « Pylance souligne `from sqlalchemy import …` en rouge »
Pylance utilise le Python global de VS Code, pas le venv. Le code
**tourne** correctement (les smoke tests passent). Pour faire taire
Pylance : `Ctrl+Shift+P` → *Python: Select Interpreter* →
`backend/.venv/Scripts/python.exe`.

### « Aucune action n'apparaît sur le 1ᵉʳ rapport »
Normal : sans baseline (pas de rapport précédent), seules les actions
**globales** (qualité, complétude) apparaissent. Le 2ᵉ rapport déclenche
les comparaisons Δ% colonne par colonne.

### « L'e-mail d'alerte n'arrive pas »
SMTP optionnel en dev. Vérifier dans `backend/.env` :
```
SMTP_HOST=...
SMTP_PORT=587
SMTP_USER=...
SMTP_PASSWORD=...
SMTP_FROM=ayudai@example.com
```
Sans config SMTP, l'alerte est **quand même** persistée dans
`ai_summary_json.triggered_alerts` et visible dans l'UI — seul l'envoi
mail est skipé (warning loggé).

### « Comment ajouter un profil métier ? »
Un seul fichier : `backend/app/services/insight_profiles.py`. Ajoute une
entrée dans `PROFILES`, ça apparaît automatiquement dans le dropdown
de `GenerateReportDialog`.

### « Comment brancher un vrai LLM ? »
Dans `backend/.env` :
```
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
```
Sans clé, AyudAI fonctionne **à 100 %** en mode déterministe (les smoke
tests Phase 1/2/3 passent sans LLM).

### « Reset complet du dev »
```powershell
$procs = Get-CimInstance Win32_Process | ? { $_.CommandLine -like "*dev_run.py*" }
$procs | % { Stop-Process -Id $_.ProcessId -Force }
Remove-Item backend\ayudai_dev.db -ErrorAction SilentlyContinue
```
Puis relancer `dev_run.py`. Tables recréées, comptes vides.

### Smoke tests
À la racine :
```powershell
backend\.venv\Scripts\python.exe smoke_test.py            # Phase 1
backend\.venv\Scripts\python.exe smoke_test_phase2.py     # Phase 2
backend\.venv\Scripts\python.exe smoke_test_phase3.py     # Phase 3
```
Les trois doivent imprimer `OK …` à la fin.

---

**Bon rapport. 📊**
