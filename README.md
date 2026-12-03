# Pokémon TCG Forward-Deployed Ingestion & Analytics API

[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)
[![Pydantic](https://img.shields.io/badge/Pydantic-v2-e92063.svg)](https://docs.pydantic.dev/)
[![Storage](https://img.shields.io/badge/Storage-Apache%20Parquet-orange.svg)](https://parquet.apache.org/)
[![CI](https://github.com/AshutoshTembhekar/pokemon-tcg-fde-api/actions/workflows/ci.yaml/badge.svg)](https://github.com/AshutoshTembhekar/pokemon-tcg-fde-api/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

🌐 **[Launch Live Analytics & Quarantine Explorer](https://ashutoshtembhekar.github.io/pokemon-tcg-fde-api/)**

A production-grade **Forward-Deployed Data Engineering (FDE)** microservice built with **FastAPI**, **Pydantic v2**, and **Apache Parquet**. The service ingests live Pokémon Trading Card Game (TCG) expansion data from the **TCGdex REST API**, enforces strict domain schema contracts with automated bad-record quarantine, persists normalized datasets to columnar Parquet storage, and serves SLA-monitored analytics endpoints.

---

## System Architecture

```mermaid
flowchart LR
    A["🌐 TCGdex REST API\n(api.tcgdex.net/v2/en)"] -->|Async HTTPX Ingestion| B["⚙️ Ingestion Connector\n(src/connector.py)"]
    B -->|Offline Fallback Snapshot| C["📄 Raw JSON Cache\n(data/raw/*.json)"]
    B -->|Raw Card Payloads| D["🛡️ Pydantic v2 Validator\n& Quarantine Gate\n(src/validator.py)"]
    D -->|Valid Schema &\nDerived Metrics| E["📦 Apache Parquet Store\n(data/processed/*.parquet)"]
    D -->|Corrupt / Missing\nHP, Type, Rarity| F["🚨 Quarantine Audit Log\n(quarantine_log.json)"]
    E -->|Sub-250ms\nColumnar Queries| G["🚀 FastAPI REST Layer\n(X-API-Key Protected)\n(src/api.py)"]
    F -->|Audit Inspection| G
    G -->|JSON Responses| H["🧪 Postman Suite &\nClient Apps"]
```

---

## Engineering Highlights

- **Resilient Upstream Ingestion (`src/connector.py`):** Asynchronous `httpx` client fetching expansion metadata and granular card payloads with automatic raw JSON snapshotting (`data/raw/{set_id}.json`) to guarantee deterministic offline fallback if upstream APIs rate-limit or degrade.
- **Domain Schema Enforcement & Quarantine (`src/validator.py`):** Pydantic v2 validation pipeline enforcing business rules (e.g., `Pokemon`-category cards must possess positive integer HP, elemental typing, and valid rarity tiers). Malformed records are isolated into an auditable quarantine log rather than crashing batch runs.
- **Derived Analytical Features:** Automatically extracts numeric attack ceilings across multi-attack movesets and computes `damage_per_hp_ratio` combat efficiency metrics during ingestion.
- **Columnar Parquet Persistence (`src/api.py`):** Stores validated expansion datasets in compressed Apache Parquet (`pyarrow`), enabling sub-250ms filtered queries and analytical aggregations without external database overhead.
- **API Security & Automated Verification:** Protected via `X-API-Key` header dependency injection, validated by a 6-test `pytest` unit/integration suite (`tests/test_api.py` & `tests/test_serving_routes.py`), Ruff static linting, GitHub Actions CI (`.github/workflows/ci.yaml`), Docker Compose, and a portable Postman v2.1 collection (`postman/`).

---

## Repository Structure

| Path | Layer | Description |
| :--- | :--- | :--- |
| `.github/workflows/ci.yaml` | **CI/CD** | Automated Ruff static analysis and Pytest execution on every push and pull request |
| `docs/index.html` | **Live Demo** | Interactive GitHub Pages explorer for Parquet card queries and Pydantic quarantine rules |
| `src/connector.py` | **Ingestion** | Asynchronous TCGdex REST API client with local raw JSON fallback caching |
| `src/validator.py` | **Quality** | Pydantic v2 domain models, derived combat metrics, and record quarantine gate |
| `src/api.py` | **Serving** | FastAPI REST service with `X-API-Key` auth and Parquet-backed analytics routes |
| `tests/` | **Testing** | Automated unit & integration suite (`test_api.py` + `test_serving_routes.py`) |
| `postman/` | **API Suite** | Portable Postman v2.1 collection (`Pokemon_TCG_FDE.postman_collection.json`) & environment |
| `Dockerfile` & `docker-compose.yml` | **Container** | One-command containerized deployment with persistent `./data` volume mount |
| `data/raw/` | **Bronze Layer** | Raw upstream JSON snapshots (`{set_id}.json`) |
| `data/processed/` | **Silver/Gold Layer** | Clean columnar Apache Parquet files (`{set_id}.parquet`) and `quarantine_log.json` |
| `requirements.txt` | **Dependencies** | Pinned runtime and testing packages (`fastapi`, `pydantic`, `pyarrow`, `httpx`, `pytest`) |

---

## API Reference

All `/v1/*` endpoints require the header: `X-API-Key: fde-tcg-dev-key-2026` (configurable via `FDE_API_KEY` environment variable).

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Public | Liveness and service health check |
| `POST` | `/v1/sync/set/{set_id}?limit=50` | Required | Ingests expansion cards from TCGdex, quarantines invalid records, and writes `{set_id}.parquet` |
| `GET` | `/v1/cards?set_id=base1&min_hp=50` | Required | Queries Parquet store with optional `primary_type`, `min_hp`, and `limit` filters |
| `GET` | `/v1/sets/{set_id}/analytics` | Required | Computes rarity distribution, mean HP by elemental type, and top damage-efficiency cards |
| `GET` | `/v1/quarantine` | Required | Returns rejected card payloads alongside exact Pydantic/domain failure reasons |

---

## Sample Analytics Response (`GET /v1/sets/base1/analytics`)

```json
{
  "set_id": "base1",
  "total_clean_cards": 15,
  "rarity_distribution": {
    "Rare": 15
  },
  "mean_hp_by_type": {
    "Fire": 120.0,
    "Water": 100.0,
    "Psychic": 80.0
  },
  "top_damage_efficiency_cards": [
    {
      "card_id": "base1-4",
      "name": "Charizard",
      "hp": 120,
      "max_attack_damage": 100,
      "damage_per_hp_ratio": 0.8333
    }
  ]
}
```

---

## Getting Started

### Option A — One-Command Docker Compose (Recommended)
```bash
git clone [https://github.com/AshutoshTembhekar/pokemon-tcg-fde-api.git](https://github.com/AshutoshTembhekar/pokemon-tcg-fde-api.git)
cd pokemon-tcg-fde-api
docker compose up --build
```

### Option B — Local Setup & Execution
```bash
# 1. Install dependencies
py -m pip install -r requirements.txt

# 2. Run static linter and automated test suite
py -m ruff check src/ tests/
py -m pytest tests/ -v

# 3. Launch the FastAPI server (Swagger UI available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs))
py -m uvicorn src.api:app --reload --port 8000
```

---

## Triggering an Ingestion & Analytics Workflow

```bash
# Sync 40 cards from Base Set (base1) into Apache Parquet
curl -X POST "[http://127.0.0.1:8000/v1/sync/set/base1?limit=40](http://127.0.0.1:8000/v1/sync/set/base1?limit=40)" \
  -H "X-API-Key: fde-tcg-dev-key-2026"

# Query aggregated set KPIs
curl -X GET "[http://127.0.0.1:8000/v1/sets/base1/analytics](http://127.0.0.1:8000/v1/sets/base1/analytics)" \
  -H "X-API-Key: fde-tcg-dev-key-2026"
```

---

## License
Released under the [MIT License](LICENSE).

## Author
**Ashutosh Tembhekar**  
Data & Analytics Professional  
[GitHub](https://github.com/AshutoshTembhekar) | [LinkedIn](https://www.linkedin.com/in/ashutoshtembhekar/)