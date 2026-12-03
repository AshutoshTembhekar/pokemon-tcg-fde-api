import os
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from src.api import app

client = TestClient(app)
API_KEY = os.getenv("FDE_API_KEY", "fde-tcg-dev-key-2026")
HEADERS = {"X-API-Key": API_KEY}


@pytest.fixture
def seed_sample_parquet():
    """Seed a deterministic sample Parquet dataset for offline route verification."""
    processed_dir = Path("data/processed")
    processed_dir.mkdir(parents=True, exist_ok=True)
    parquet_path = processed_dir / "ci_test_set.parquet"

    sample_df = pd.DataFrame(
        [
            {
                "card_id": "ci-1",
                "set_id": "ci_test_set",
                "name": "Charizard",
                "category": "Pokemon",
                "hp": 120,
                "primary_type": "Fire",
                "rarity": "Rare",
                "max_attack_damage": 100,
                "damage_per_hp_ratio": 0.8333,
            },
            {
                "card_id": "ci-2",
                "set_id": "ci_test_set",
                "name": "Blastoise",
                "category": "Pokemon",
                "hp": 100,
                "primary_type": "Water",
                "rarity": "Rare",
                "max_attack_damage": 60,
                "damage_per_hp_ratio": 0.6000,
            },
            {
                "card_id": "ci-3",
                "set_id": "ci_test_set",
                "name": "Charmander",
                "category": "Pokemon",
                "hp": 50,
                "primary_type": "Fire",
                "rarity": "Common",
                "max_attack_damage": 30,
                "damage_per_hp_ratio": 0.6000,
            },
        ]
    )
    sample_df.to_parquet(parquet_path, index=False)
    yield "ci_test_set"
    if parquet_path.exists():
        parquet_path.unlink()


def test_cards_endpoint_filters_parquet_store(seed_sample_parquet):
    """Verify GET /v1/cards filters by set_id, primary_type, and min_hp."""
    response = client.get(
        f"/v1/cards?set_id={seed_sample_parquet}&primary_type=Fire&min_hp=80",
        headers=HEADERS,
    )
    assert response.status_code == 200
    payload = response.json()
    records = payload if isinstance(payload, list) else next((v for v in payload.values() if isinstance(v, list)), [])
    assert len(records) == 1
    assert records[0]["name"] == "Charizard"


def test_set_analytics_endpoint_aggregates_kpis(seed_sample_parquet):
    """Verify GET /v1/sets/{set_id}/analytics computes rarity and mean HP KPIs."""
    response = client.get(
        f"/v1/sets/{seed_sample_parquet}/analytics",
        headers=HEADERS,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total_clean_cards"] == 3
    assert data["rarity_distribution"]["Rare"] == 2
    assert data["mean_hp_by_type"]["Fire"] == 85.0


def test_quarantine_endpoint_returns_authenticated_response():
    """Verify GET /v1/quarantine responds cleanly with valid X-API-Key."""
    response = client.get("/v1/quarantine", headers=HEADERS)
    assert response.status_code == 200