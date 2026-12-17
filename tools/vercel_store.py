"""Run the existing file-backed services against a transactional Postgres snapshot."""
import logging
import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import psycopg
from psycopg.types.json import Jsonb

DATA_FILES = (
    "accounts.json", "applications.json", "events.json",
    "overrides.json", "registrations.json", "audit.jsonl",
)


def connect():
    # Both names are supplied by the Neon Marketplace integration.
    database_url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
    if not database_url:
        logging.getLogger(__name__).error(
            "EvAtlas database configuration missing: DATABASE_URL and POSTGRES_URL are absent"
        )
        raise RuntimeError("EvAtlas database connection is not configured")
    return psycopg.connect(database_url, connect_timeout=5)


@contextmanager
def snapshot(*, read_only=False):
    with connect() as db:
        query = "SELECT payload FROM evatlas_state WHERE id = 1"
        if not read_only:
            db.execute("SET LOCAL lock_timeout = '5s'")
            query += " FOR UPDATE"
        row = db.execute(query).fetchone()
        if row is None:
            raise RuntimeError("EvAtlas database has not been initialized")
        state = row[0]
        with TemporaryDirectory() as directory:
            data_dir = Path(directory)
            for name in DATA_FILES:
                if name in state:
                    (data_dir / name).write_text(state[name], encoding="utf-8")
            yield data_dir, state
            if read_only:
                return
            for name in DATA_FILES:
                path = data_dir / name
                if path.is_file():
                    state[name] = path.read_text(encoding="utf-8")
            db.execute("UPDATE evatlas_state SET payload = %s WHERE id = 1", (Jsonb(state),))


def initialize():
    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS evatlas_state (
                id integer PRIMARY KEY CHECK (id = 1),
                payload jsonb NOT NULL
            )
        """)
        db.execute("INSERT INTO evatlas_state VALUES (1, '{}'::jsonb) ON CONFLICT DO NOTHING")


def restore_auth(service, state):
    controls = state.get("auth_controls", {})
    for name in ("login_failures", "locked_until"):
        setattr(service, name, {tuple(key): value for key, value in controls.get(name, [])})
    for name in ("signups", "otp_sends", "otp_client_sends", "verify_failures", "resets"):
        setattr(service, name, controls.get(name, {}))
    service.otps = {
        email: {**item, "salt": bytes.fromhex(item["salt"]), "hash": bytes.fromhex(item["hash"])}
        for email, item in controls.get("otps", {}).items()
    }


def save_auth(service, state):
    now = service.clock()
    controls = {
        "login_failures": [
            (key, times) for key, times in service.login_failures.items()
            if times and times[-1] > now - 3600
        ],
        "locked_until": [(key, expiry) for key, expiry in service.locked_until.items() if expiry > now],
        "otps": {
            email: {**item, "salt": item["salt"].hex(), "hash": item["hash"].hex()}
            for email, item in service.otps.items() if item["expires"] > now
        },
        "resets": {key: item for key, item in service.resets.items() if item["expires"] > now},
    }
    for name in ("signups", "otp_sends", "otp_client_sends", "verify_failures"):
        controls[name] = {
            key: times for key, times in getattr(service, name).items()
            if times and times[-1] > now - 3600
        }
    state["auth_controls"] = controls
