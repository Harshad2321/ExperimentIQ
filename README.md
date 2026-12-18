<div align="center">

# ExperimentIQ

### Marketing Experimentation & Causal Analytics Platform

**Turn randomized marketing experiments into statistically validated, actionable business decisions.**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.141-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.6-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-T--Learner-F7931E?logo=scikit-learn&logoColor=white)](https://scikit-learn.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-Manifests-326CE5?logo=kubernetes&logoColor=white)](https://kubernetes.io/)
[![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-CI-2088FF?logo=github-actions&logoColor=white)](https://github.com/features/actions)

</div>

<p align="center">
  <img src="docs/images/dashboard.png" alt="ExperimentIQ Main Dashboard" width="95%" />
</p>

---

## Table of Contents

- [1. Business Problem & Product Overview](#1-business-problem--product-overview)
- [2. Screenshots](#2-screenshots)
- [3. Real Dataset & Data Provenance](#3-real-dataset--data-provenance)
- [4. Actual Experiment Results](#4-actual-experiment-results)
- [5. Statistical Methodology](#5-statistical-methodology)
- [6. Uplift Modeling (T-Learner)](#6-uplift-modeling-t-learner)
- [7. Business Recommendation Engine](#7-business-recommendation-engine)
- [8. System Architecture](#8-system-architecture)
- [9. Technology Stack](#9-technology-stack)
- [10. API Documentation](#10-api-documentation)
- [11. Project Structure](#11-project-structure)
- [12. Local Setup & Docker](#12-local-setup--docker)
- [13. Testing](#13-testing)
- [14. Kubernetes & Cloud Deployment](#14-kubernetes--cloud-deployment)
- [15. CI/CD Pipeline](#15-cicd-pipeline)
- [16. Future Roadmap](#16-future-roadmap)
- [17. Author & Project Links](#17-author--project-links)

---

## 1. Business Problem & Product Overview

Marketing and growth teams routinely run A/B tests on email campaigns, promotions, and product experiences. However, simply comparing raw conversion percentages (`Treatment % > Control %`) frequently leads to flawed decisions caused by:

- **Sample Ratio Mismatch (SRM):** Randomization or logging bugs that skew arm sizes and invalidate causal inference.
- **Underpowered Tests:** Small samples where true effects cannot be reliably distinguished from noise.
- **Multiple-Testing Inflation:** Slicing results across dozens of customer segments without family-wise error rate control.
- **Conflating Statistical vs. Practical Significance:** Shipping tiny lifts that are statistically significant only because of large sample sizes, or ignoring commercial impact.
- **Average-Effect Blindness:** Missing heterogeneous treatment effects (HTE) across customer tenure, channel, and historical spend.

**ExperimentIQ** helps product, marketing, and data teams answer seven core questions end-to-end:

1. **Does a campaign actually improve conversions?** (Two-proportion z-test & chi-square independence)
2. **Is the observed improvement statistically significant?** (P-values & 95% confidence intervals)
3. **Is the experiment correctly randomized?** (Automated SRM chi-square goodness-of-fit check)
4. **How large is the treatment effect?** (Absolute lift, relative lift, and spend per user)
5. **Which customer segments respond best?** (Holm-Bonferroni adjusted segment explorer & T-Learner uplift)
6. **Is the experiment adequately powered?** (Achieved statistical power & Minimum Detectable Effect)
7. **Should the business scale, target, hold, or investigate?** (Automated decision engine)

---

## 2. Screenshots

<table>
  <tr>
    <td width="50%" align="center">
      <strong>Conversion Rate &amp; 95% Wilson CI</strong><br/>
      <img src="docs/images/conversion-analysis.png" alt="Conversion Analysis" width="100%" />
    </td>
    <td width="50%" align="center">
      <strong>Statistical Rigor, SRM &amp; Power Analysis</strong><br/>
      <img src="docs/images/statistical-analysis.png" alt="Statistical Analysis" width="100%" />
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <strong>Segment Explorer (Holm-Adjusted)</strong><br/>
      <img src="docs/images/segment-explorer.png" alt="Segment Explorer" width="100%" />
    </td>
    <td width="50%" align="center">
      <strong>T-Learner Uplift Heatmap &amp; Evaluation</strong><br/>
      <img src="docs/images/uplift-analysis.png" alt="Uplift Analysis" width="100%" />
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <strong>Dataset Provenance &amp; Experiment Details</strong><br/>
      <img src="docs/images/dataset-provenance.png" alt="Dataset Provenance" width="100%" />
    </td>
    <td width="50%" align="center">
      <strong>Custom Experiment CSV Simulator</strong><br/>
      <img src="docs/images/csv-simulator.png" alt="CSV Simulator" width="100%" />
    </td>
  </tr>
</table>

---

## 3. Real Dataset & Data Provenance

ExperimentIQ uses the real-world **Kevin Hillstrom — MineThatData E-Mail Analytics Data Mining Challenge (2008)** dataset.

- **Source URL:** `http://www.minethatdata.com/Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv`
- **Local Path:** `backend/data/hillstrom.csv` (and root CSV)
- **Original Sample Size:** `64,000` customers randomized across three experimental arms:
  - `No E-Mail`: `21,306` customers (**Control** in primary experiment)
  - `Mens E-Mail`: `21,307` customers (**Treatment** in primary experiment)
  - `Womens E-Mail`: `21,387` customers (**Excluded** from primary two-arm comparison to isolate the Men's E-Mail treatment effect cleanly against the No E-Mail holdout)
- **Primary Experiment Sample:** `42,613` customers (`21,306` control + `21,307` treatment).

### Source & Derived Columns

| Column | Type | Origin | Description |
| --- | --- | --- | --- |
| `recency` | Integer | Source | Months since last purchase (`1`–`12`) |
| `history_segment` | String | Source | Historical 12-month spend bracket (`1) $0 - $100` to `7) $1,000 +`) |
| `history` | Float | Source | Actual dollar value spent in the past year |
| `mens` / `womens` | Binary | Source | Purchased men's / women's merchandise in past year (`0`/`1`) |
| `zip_code` | String | Source | Geographic classification (`Urban`, `Surburban`, `Rural`) |
| `newbie` | Binary | Source | New customer in past 12 months (`0`/`1`) |
| `channel` | String | Source | Historical shopping channel (`Phone`, `Web`, `Multichannel`) |
| `segment` | String | Source | Randomized campaign assignment (`No E-Mail`, `Mens E-Mail`, `Womens E-Mail`) |
| `visit` | Binary | Source | Post-treatment site visit within 2 weeks (`0`/`1`) |
| `conversion` | Binary | Source | Post-treatment purchase conversion within 2 weeks (`0`/`1`) |
| `spend` | Float | Source | Post-treatment dollar spend within 2 weeks |
| `customer_id` | String | Derived | Deterministic ID (`hillstrom_000001`–`hillstrom_064000`) |
| `variant` | String | Derived | Normalized arm (`control` = `No E-Mail`, `treatment` = `Mens E-Mail`) |
| `customer_type` | String | Derived | `New` (`newbie=1`) vs. `Returning` (`newbie=0`) |
| `recency_group` | String | Derived | `1-3 months`, `4-6 months`, `7-9 months`, `10-12 months` |
| `previous_purchase_behavior` | String | Derived | `Mens Only`, `Womens Only`, `Both Mens & Womens`, `Neither` |

### Data Quality & Limitations

- **Validation:** Ingestion enforces required schema columns, drops rows with missing critical fields, and validates that `conversion` is strictly binary (`0` or `1`).
- **Idempotency:** Startup ingestion checks if `hillstrom_mens_email_vs_no_email` is already populated before inserting, preventing duplicate records across restarts.
- **Unavailable Features:** `device_type` is **not** present in the 2008 Hillstrom dataset and is intentionally not fabricated; this is explicitly documented in `/experiments` and the UI.

---

## 4. Actual Experiment Results

All metrics below are computed directly by the ExperimentIQ backend from the `42,613` primary Hillstrom records:

| Metric | Control (`No E-Mail`) | Treatment (`Mens E-Mail`) |
| --- | --- | --- |
| **Participants** | `21,306` | `21,307` |
| **Conversions (2-week)** | `122` | `267` |
| **Conversion Rate** | `0.5726%` | `1.2531%` |
| **95% Wilson CI** | `[0.4798%, 0.6832%]` | `[1.1123%, 1.4115%]` |
| **Total Spend / Avg Spend per User** | `$13,908.33` (`$0.6528`) | `$30,311.69` (`$1.4226`) |

| Hypothesis Test & Diagnostic | Computed Result | Interpretation |
| --- | --- | --- |
| **Absolute Conversion Lift** | `+0.6805` percentage points | `95% CI: [+0.5000%, +0.8610%]` (excludes 0%) |
| **Relative Conversion Lift** | `+118.84%` | More than 2x baseline conversion rate |
| **Two-Proportion Z-Test** | `z = 7.3851`, `p = 1.52e-13` | Highly statistically significant (`p < 0.05`) |
| **Chi-Square Independence** | `chi2 = 54.5399`, `p = 1.52e-13` | Confirms non-independence of variant & conversion |
| **Sample Ratio Mismatch (SRM)** | `chi2 = 0.000023`, `p = 0.9961` | **No SRM detected** (`50.0012%` observed vs `50.0%` expected) |
| **Achieved Statistical Power** | `100.0%` | Well above `80%` target power |
| **Minimum Detectable Effect (80% power)** | `0.2048%` abs (`35.77%` rel) | Observed lift (`+0.6805%`) exceeds MDE by >3x |
| **Practical Significance Threshold** | `0.10%` abs (`0.001`) | Observed lift exceeds practical threshold |
| **Platform Recommendation** | **`SHIP / SCALE`** | Valid randomization + statistically & practically significant gain |

### Business Interpretation

Sending the Men's Merchandise E-Mail more than doubled 2-week purchase conversion (`0.5726%` → `1.2531%`) and more than doubled average revenue per user (`$0.65` → `$1.42`) with zero evidence of Sample Ratio Mismatch (`p = 0.9961`). Strongest segment lifts (Holm-Bonferroni adjusted) appeared in:
- `history_segment = 6) $750 - $1,000`: `+2.00%` abs lift (`+415.1%` rel, adj `p = 0.0204`, `n = 1,266`)
- `previous_purchase_behavior = Both Mens & Womens`: `+1.50%` abs lift (`+161.1%` rel, adj `p = 0.0013`, `n = 4,330`)
- `channel = Multichannel`: `+1.02%` abs lift (`+147.2%` rel, adj `p = 0.0053`, `n = 5,183`)

*Note: Higher conversion alone does not guarantee net profitability—email send costs, unsubscribe/opt-out rates, and gross margins must be weighed alongside revenue per user (`+$0.77/user`).*

---

## 5. Statistical Methodology

All formulas below match `backend/app/stats.py` directly:

- **Conversion Rate:**
  $$\hat{p}_g = \frac{c_g}{n_g}, \quad g \in \{\text{control}, \text{treatment}\}$$

- **Absolute & Relative Conversion Lift:**
  $$\Delta_{\text{abs}} = \hat{p}_t - \hat{p}_c, \qquad \Delta_{\text{rel}} = \frac{\hat{p}_t - \hat{p}_c}{\hat{p}_c}$$

- **Hypotheses & Two-Proportion Z-Test** (`statsmodels.stats.proportion.proportions_ztest`):
  $$H_0: p_t - p_c = 0 \qquad \text{vs.} \qquad H_1: p_t - p_c \neq 0$$
  $$z = \frac{\hat{p}_t - \hat{p}_c}{\sqrt{\hat{p}_{\text{pool}}(1 - \hat{p}_{\text{pool}})\left(\frac{1}{n_c} + \frac{1}{n_t}\right)}}, \qquad \hat{p}_{\text{pool}} = \frac{c_c + c_t}{n_c + n_t}$$

- **95% Confidence Interval for Lift (Unpooled Wald):**
  $$\Delta_{\text{abs}} \pm z_{1-\alpha/2}\sqrt{\frac{\hat{p}_c(1-\hat{p}_c)}{n_c} + \frac{\hat{p}_t(1-\hat{p}_t)}{n_t}}$$
  *(Individual arm CIs use the Wilson score interval.)*

- **Pearson Chi-Square Independence Test** (`scipy.stats.chi2_contingency(..., correction=False)`):
  $$\chi^2 = \sum \frac{(O_{ij} - E_{ij})^2}{E_{ij}}$$

- **Sample Ratio Mismatch (SRM)** (`scipy.stats.chisquare`):
  $$\chi^2_{\text{SRM}} = \frac{(n_c - E_c)^2}{E_c} + \frac{(n_t - E_t)^2}{E_t}, \quad \text{flagged when } p < 0.001$$

- **Minimum Detectable Effect (MDE) & Achieved Power:**
  $$\text{MDE}_{\text{abs}} = (z_{1-\alpha/2} + z_{1-\beta})\sqrt{\hat{p}_c(1-\hat{p}_c)\left(\frac{1}{n_c} + \frac{1}{n_t}\right)}$$

- **Multiple Comparisons:** Segment p-values are adjusted using the **Holm-Bonferroni** step-down procedure (`statsmodels.stats.multitest.multipletests(..., method="holm")`), and segments with `< 200` total users (or `< 100` per arm) are flagged as low-sample.

---

## 6. Uplift Modeling (T-Learner)

Ordinary conversion models predict $P(Y=1 \mid X)$, which targets customers who would buy anyway ("sure things"). **Uplift modeling** estimates the **Conditional Average Treatment Effect (CATE)**:

$$\text{Uplift}(X) = \hat{\tau}(X) = \hat{P}(Y=1 \mid T=1, X) - \hat{P}(Y=1 \mid T=0, X)$$

```mermaid
flowchart LR
    X["Pre-Treatment Features X<br/>(recency, history, history_segment,<br/>mens_history, womens_history,<br/>zip_code, newbie, channel)"] --> Prep["ColumnTransformer<br/>(OneHotEncoder + StandardScaler)"]
    Prep -->|"Control Arm (T=0)"| MC["HistGradientBoostingClassifier<br/>(Control Model)"]
    Prep -->|"Treatment Arm (T=1)"| MT["HistGradientBoostingClassifier<br/>(Treatment Model)"]
    MC -->|"P(Y=1 | T=0, X)"| Diff["tau(X) = P_T(X) - P_C(X)"]
    MT -->|"P(Y=1 | T=1, X)"| Diff
    Diff --> Seg["Segment-Level Uplift Heatmap<br/>& Incremental Conversions"]
```

- **Strict Feature Hygiene:** Post-treatment columns (`conversion`, `converted`, `visit`, `spend`, `variant`, `raw_segment`) are explicitly blocked (`ValueError` raised if passed).
- **Held-Out Evaluation (`70%` train = `29,829` / `30%` stratified test = `12,784`):**
  - Control ROC-AUC: `0.5803` | Brier Score: `0.005771`
  - Treatment ROC-AUC: `0.5912` | Brier Score: `0.012345`
  - Mean Predicted Uplift (test): `+0.6870%` vs. Observed Test ATE: `+0.6727%`
  - Top-Decile Observed Uplift: `+1.4050%` vs. Bottom-Decile Observed Uplift: `+0.2837%`
- **Limitations:** Because each customer is observed under only one assignment (the fundamental problem of causal inference), individual counterfactual outcomes are unobservable. T-Learner scores are model-based estimates intended for **segment-level prioritization**, not guaranteed individual-level causal certainty.

---

## 7. Business Recommendation Engine

```mermaid
flowchart TD
    Start["Computed Summary & Segment Results"] --> SRM{"SRM Detected<br/>(p < 0.001)?"}
    SRM -- Yes --> Inv["INVESTIGATE EXPERIMENT"]
    SRM -- No --> Neg{"Significant Negative<br/>Lift (p < 0.05, lift < 0)?"}
    Neg -- Yes --> DNS["DO NOT SHIP"]
    Neg -- No --> Pos{"Significant Positive Lift<br/>& >= Practical Threshold?"}
    Pos -- Yes --> Ship["SHIP / SCALE"]
    Pos -- No --> Seg{"Holm-Adjusted Significant<br/>Positive Segments?"}
    Seg -- Yes --> TR["TARGETED ROLLOUT"]
    Seg -- No --> Inc["INCONCLUSIVE"]
```

For the Hillstrom Men's E-Mail experiment, all rollout criteria are met, producing **`SHIP / SCALE`**.

---

## 8. System Architecture

```mermaid
flowchart TD
    CSV["Hillstrom CSV / Custom CSV Upload"] --> Ingest["Data Validation & Ingestion (ingest.py)"]
    Ingest --> PG[("PostgreSQL 16 / SQLite")]
    PG --> API["FastAPI REST Backend (routers/)"]
    API --> Stats["Statistical Engine (stats.py)"]
    API --> Uplift["T-Learner Uplift (uplift.py)"]
    Stats --> Rec["Recommendation Engine (recommendations.py)"]
    Uplift --> Rec
    API --> UI["React + TypeScript Analytics UI"]
    UI --> Charts["Recharts Visualizations & Uplift Heatmap"]
```

- **Backend (`backend/app/`):** Modular FastAPI service with SQLAlchemy 2.0 ORM, startup idempotent ingestion, cached `ComputedResult` payloads, and an isolated `/simulate` endpoint.
- **Database:** PostgreSQL 16 in Docker/Kubernetes (`experiments`, `customer_assignments`, `conversion_outcomes`, `computed_results`).
- **Frontend (`frontend/src/`):** Dark navy sidebar + light enterprise dashboard built with React 18, TypeScript, Tailwind CSS, Axios service layer, and Recharts.

---

## 9. Technology Stack

| Category | Technologies |
| --- | --- |
| **Frontend** | React 18, TypeScript 5.6, Vite 5, Tailwind CSS 3, Axios |
| **Visualization** | Recharts 2, Lucide React Icons |
| **Backend** | Python 3.12, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.0 |
| **Database** | PostgreSQL 16, psycopg2-binary (SQLite for local dev/tests) |
| **Statistics** | SciPy, Statsmodels (`proportions_ztest`, `multipletests`) |
| **Data Science / ML** | Pandas, NumPy, Scikit-learn (`HistGradientBoostingClassifier`, `ColumnTransformer`) |
| **Testing & Linting** | Pytest, HTTPX, Ruff, ESLint |
| **Containerization** | Docker, Docker Compose, Nginx |
| **Orchestration & CI/CD** | Kubernetes manifests, GitHub Actions |

---

## 10. API Documentation

Interactive Swagger UI: **`http://localhost:8000/docs`**

| Method | Endpoint | Query / Body | Description |
| --- | --- | --- | --- |
| `GET` | `/health` | — | DB connectivity and seeded Hillstrom record counts |
| `GET` | `/experiments` | — | List registered experiments with data quality checks |
| `GET` | `/experiments/{experiment_id}` | `experiment_id` (path) | Detailed metadata, hypothesis, and provenance |
| `GET` | `/results/summary` | `experiment_id`, `expected_treatment_ratio` | Conversion rates, z-test, chi-square, SRM, power, MDE |
| `GET` | `/results/segments` | `experiment_id` | Segment breakdown with Holm-adjusted p-values |
| `GET` | `/results/uplift` | `experiment_id` | T-Learner held-out evaluation & segment uplift estimates |
| `GET` | `/results/recommendation` | `experiment_id`, `expected_treatment_ratio` | Business decision, reasoning, and next actions |
| `POST` | `/results/refresh` | `experiment_id` | Recompute and refresh cached results |
| `POST` | `/simulate` | `file` (CSV), `expected_treatment_ratio` (form) | In-memory analysis of uploaded CSV (`variant`, `converted` required; optional `channel`, `customer_type`, `history_segment`) |

### Example `curl` Commands

```bash
curl http://localhost:8000/health
curl http://localhost:8000/results/summary
curl http://localhost:8000/results/recommendation
curl -X POST http://localhost:8000/simulate -F "file=@sample.csv" -F "expected_treatment_ratio=0.5"
```

---

## 11. Project Structure

```text
ExperimentIQ/
├── .github/workflows/ci.yml
├── backend/
│   ├── app/
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── experiments.py
│   │   │   ├── health.py
│   │   │   ├── results.py
│   │   │   └── simulate.py
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── ingest.py
│   │   ├── main.py
│   │   ├── models.py
│   │   ├── recommendations.py
│   │   ├── schemas.py
│   │   ├── services.py
│   │   ├── stats.py
│   │   └── uplift.py
│   ├── data/hillstrom.csv
│   ├── tests/
│   │   ├── test_api.py
│   │   ├── test_ingestion.py
│   │   ├── test_stats.py
│   │   └── test_uplift.py
│   ├── Dockerfile
│   ├── pyproject.toml
│   └── requirements.txt
├── docs/images/
│   ├── conversion-analysis.png
│   ├── csv-simulator.png
│   ├── dashboard.png
│   ├── dataset-provenance.png
│   ├── segment-explorer.png
│   ├── statistical-analysis.png
│   └── uplift-analysis.png
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── services/api.ts
│   │   ├── types/api.ts
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   └── styles.css
│   ├── Dockerfile
│   ├── eslint.config.js
│   ├── index.html
│   ├── nginx.conf
│   ├── package.json
│   ├── postcss.config.js
│   ├── tailwind.config.js
│   ├── tsconfig.json
│   └── vite.config.ts
├── k8s/
│   ├── backend.yaml
│   ├── configmap.yaml
│   ├── frontend.yaml
│   ├── ingress.yaml
│   ├── namespace.yaml
│   ├── postgres.yaml
│   └── secret.yaml
├── docker-compose.yml
├── Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv
└── README.md
```

---

## 12. Local Setup & Docker

### Prerequisites
- **Python 3.12+**, **Node.js 20+**, **Git**, and **Docker Desktop** (for containerized deployment).

### Development Mode (Tested on Windows PowerShell)

```powershell
git clone https://github.com/Harshad2321/ExperimentIQ.git
cd ExperimentIQ

# Terminal 1 — Backend (SQLite local dev; set DATABASE_URL for PostgreSQL)
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev -- --port 5173
```

- **Frontend:** http://localhost:5173
- **Backend API:** http://localhost:8000
- **Swagger UI:** http://localhost:8000/docs

### Docker Compose Deployment

`docker-compose.yml` defines three services: `db` (`postgres:16-alpine` with persistent `pgdata` volume and `pg_isready` healthcheck), `backend` (waits on `db` healthy, auto-ingests `hillstrom.csv` idempotently on startup), and `frontend` (Nginx serving built React assets on port `5173` and proxying `/api/` to `backend:8000`).

```powershell
docker compose build
docker compose up -d
docker compose ps
docker compose logs -f db
docker compose logs -f backend
docker compose down        # Stops containers; pgdata volume persists
```

*(Note: Local development mode and all backend/frontend tests were verified directly in this workspace; `docker compose` commands are provided for environments with Docker Desktop / Docker Engine installed.)*

---

## 13. Testing

The test suite (`15 passed` in `pytest -v`) covers:
- **`backend/tests/test_stats.py`:** Z-test verified against `statsmodels.stats.proportion.proportions_ztest`, chi-square verified against `scipy.stats.chi2_contingency`, Wilson CIs, SRM detection, power/MDE, small-segment reliability flagging, and all 5 recommendation engine outcomes.
- **`backend/tests/test_uplift.py`:** Post-treatment feature leakage rejection and held-out T-Learner evaluation.
- **`backend/tests/test_ingestion.py`:** Hillstrom schema validation, `Womens E-Mail` exclusion, and idempotent database seeding.
- **`backend/tests/test_api.py`:** Integration tests for `/health`, `/experiments`, `/results/*`, `/results/refresh`, and `/simulate` (valid & invalid CSVs).

```powershell
cd backend
ruff check app tests
pytest -v
```

---

## 14. Kubernetes & Cloud Deployment

Production-ready manifests are provided in `k8s/` (cloud deployment architecture; not currently deployed to a live cluster):

```mermaid
flowchart LR
    Internet["HTTPS Ingress (NGINX + TLS)"] -->|"/"| FE["Frontend Deployment (2 replicas)"]
    Internet -->|"/api/*"| BE["Backend Deployment (2 replicas, non-root)"]
    BE --> CM["ConfigMap + Secret"]
    BE --> PG["PostgreSQL StatefulSet (ClusterIP, 5Gi PVC)"]
```

- **Manifests:** `namespace.yaml` (`ab-testing`), `configmap.yaml`, `secret.yaml`, `postgres.yaml` (private `ClusterIP` StatefulSet + 5Gi `PersistentVolumeClaim`), `backend.yaml` (non-root `securityContext`, readiness/liveness probes), `frontend.yaml` (Nginx + probes), `ingress.yaml`.
- **Cloud Deployment Path (AWS EKS / Google GKE / Azure AKS):**
  1. Push images to **AWS ECR**, **Google Artifact Registry**, or **Azure ACR** and update `image:` in `k8s/backend.yaml` and `k8s/frontend.yaml`.
  2. Replace `k8s/secret.yaml` placeholders with cloud secret managers / External Secrets Operator, and optionally point `DATABASE_URL` to **Amazon RDS**, **Cloud SQL**, or **Azure Database for PostgreSQL**.
  3. Install **NGINX Ingress Controller** + **cert-manager** for TLS termination and configure HorizontalPodAutoscaler (`HPA`) on CPU/memory.

---

## 15. CI/CD Pipeline

`.github/workflows/ci.yml` triggers on `push` and `pull_request` to `main` and `master`:

```mermaid
flowchart LR
    Push["Push / PR"] --> BE["backend-test-and-lint<br/>(Python 3.12, Ruff, Pytest)"]
    Push --> FE["frontend-lint-and-build<br/>(Node 20, ESLint, Vite Build)"]
    BE --> Docker["docker-build<br/>(Build Backend & Frontend Images)"]
    FE --> Docker
```

---

## 16. Future Roadmap

- **Completed:** Frequentist z-test & chi-square engine, SRM detection, power & MDE analysis, Holm-adjusted segment explorer, Scikit-learn T-Learner uplift modeling, 5-state recommendation engine, custom CSV simulator, React + Recharts dashboard, Docker Compose, Kubernetes manifests, and GitHub Actions CI.
- **Planned:** Bayesian A/B testing (Beta-Binomial posterior probabilities), CUPED variance reduction, sequential testing (alpha spending), Qini curve visualization, multi-experiment comparison UI, authentication/RBAC, PDF/CSV report exports, and Prometheus/Grafana observability.

---

## 17. Author & Project Links

**Harshad Agrawal**  
B.Tech – Artificial Intelligence & Machine Learning, Symbiosis Institute of Technology, Pune

- **GitHub:** https://github.com/Harshad2321
- **LinkedIn:** https://www.linkedin.com/in/harshad-agrawal-486964322/
- **Portfolio:** https://myself-gules-psi.vercel.app/
