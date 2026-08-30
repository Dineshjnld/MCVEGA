from __future__ import annotations

import sqlite3
import json
from pathlib import Path
from threading import Lock
from typing import Any


SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (customer_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS accounts (account_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cards (card_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS merchants (merchant_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS devices (device_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS agents (agent_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS intents (intent_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS transactions (transaction_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS attacks (attack_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS attack_scenarios (scenario_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS simulation_runs (run_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS risk_decisions (decision_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS model_versions (version TEXT PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS evaluation_runs (run_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS adaptation_runs (run_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
"""


class Store:
    def __init__(self, path: str = "mcvega.db"):
        sqlite_path = path.removeprefix("sqlite:///") if path.startswith("sqlite:///") else path
        self.path = Path(sqlite_path.removeprefix("./"))
        self.lock = Lock()
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.executescript(SCHEMA)
        self.conn.commit()
        self.memory: dict[str, dict[str, Any]] = {"scenarios": {}, "simulations": {}, "evaluations": {}, "adaptations": {}, "campaigns": {}}

    def seed_entities(self, entities: dict[str, list[dict[str, Any]]], transactions: list[dict[str, Any]]) -> None:
        """Persist the deterministic twin's bounded seed so the demo database is inspectable."""
        key_fields = {"customers": "customer_id", "accounts": "account_id", "cards": "card_id", "merchants": "merchant_id", "devices": "device_id", "agents": "agent_id", "intents": "intent_id"}
        with self.lock:
            for entity_type, rows in entities.items():
                if entity_type not in key_fields:
                    continue
                for row in rows:
                    self.conn.execute(f"INSERT OR REPLACE INTO {entity_type} ({key_fields[entity_type]}, payload) VALUES (?, ?)", (row[key_fields[entity_type]], json.dumps(row)))
            for row in transactions:
                self.conn.execute("INSERT OR REPLACE INTO transactions (transaction_id, payload) VALUES (?, ?)", (row["transaction_id"], json.dumps(row)))
            self.conn.commit()

    def put(self, table: str, key: str, payload: dict[str, Any]) -> None:
        self.memory.setdefault(table, {})[key] = payload
        # The in-memory cache powers the live demo; persistence keeps the domain schema real and inspectable.
        if table in {"scenarios", "simulations", "evaluations", "adaptations"}:
            db_table = {"scenarios": "attack_scenarios", "simulations": "simulation_runs", "evaluations": "evaluation_runs", "adaptations": "adaptation_runs"}[table]
            key_column = {"scenarios": "scenario_id", "simulations": "run_id", "evaluations": "run_id", "adaptations": "run_id"}[table]
            with self.lock:
                self.conn.execute(f"INSERT OR REPLACE INTO {db_table} ({key_column}, payload) VALUES (?, ?)", (key, json.dumps(payload)))
                self.conn.commit()

    def get(self, table: str, key: str) -> dict[str, Any] | None:
        return self.memory.get(table, {}).get(key)

    def values(self, table: str) -> list[dict[str, Any]]:
        return list(self.memory.get(table, {}).values())
