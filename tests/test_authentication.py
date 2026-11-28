"""Security and persistence tests in an isolated SQLite adapter, never user MySQL.

The adapter exercises parameterized repository operations and reopened storage.
It does not establish real MySQL DDL, grants, collation or row-lock behavior.
"""
from datetime import datetime, timedelta
from pathlib import Path
import sqlite3
import pytest
import pymysql

from src.nutrition import authentication as auth


@pytest.fixture
def account_store(tmp_path):
    path = tmp_path / "isolated_accounts.sqlite"
    db = sqlite3.connect(path)
    db.execute("""CREATE TABLE nutrition_users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        display_name TEXT NOT NULL, login_key TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL, failed_attempts INTEGER NOT NULL DEFAULT 0,
        locked_until TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    db.commit()
    db.close()
    operations = []
    class Cursor:
        def __init__(self, connection):
            self.cursor = connection.cursor()
            self.metadata = None
        def __enter__(self): return self
        def __exit__(self, *args): self.cursor.close()
        @property
        def lastrowid(self): return self.cursor.lastrowid
        def execute(self, sql, params=()):
            operations.append(sql)
            if sql.startswith("SHOW COLUMNS"):
                self.cursor.execute("PRAGMA table_info(nutrition_users)")
                self.metadata = [{"Field": row[1]} for row in self.cursor.fetchall()]
                return
            if sql.startswith("SHOW TABLE STATUS"):
                self.metadata = [{"Engine": "InnoDB"}]
                return
            if sql.startswith("SHOW INDEX"):
                self.metadata = [{"Key_name": "uq_login", "Non_unique": 0, "Seq_in_index": 1, "Column_name": "login_key", "Sub_part": None}]
                return
            self.metadata = None
            try:
                self.cursor.execute(sql.replace("%s", "?").replace(" FOR UPDATE", ""), params)
            except sqlite3.IntegrityError as error:
                raise pymysql.IntegrityError(1062, "duplicate test account") from error
        def fetchall(self):
            if self.metadata is not None: return self.metadata
            return [dict(row) for row in self.cursor.fetchall()]
        def fetchone(self):
            row = self.cursor.fetchone()
            return dict(row) if row is not None else None
    class Connection:
        def __init__(self):
            self.db = sqlite3.connect(path)
            self.db.row_factory = sqlite3.Row
        def cursor(self): return Cursor(self.db)
        def begin(self): self.db.execute("BEGIN IMMEDIATE")
        def commit(self): self.db.commit()
        def rollback(self): self.db.rollback()
        def close(self): self.db.close()
    return Connection, path, operations


def test_salted_password_hashes_and_strict_verification():
    password = "a long private passphrase"
    first, second = auth.hash_password(password), auth.hash_password(password)
    assert first != second and password not in first
    assert auth.verify_password(password, first)
    assert not auth.verify_password("another long passphrase", first)
    for invalid in ["", "invalid", first.replace("600000", "999999999"), first + "$bad", None]:
        assert not auth.verify_password(password, invalid)


@pytest.mark.parametrize("name,login,password,confirmation", [
    ("", "asha", "a long private passphrase", "a long private passphrase"),
    ("Asha", "not a username", "a long private passphrase", "a long private passphrase"),
    ("Asha", "asha@", "a long private passphrase", "a long private passphrase"),
    ("Asha", "asha", "short", "short"),
    ("Asha", "asha", "a long private passphrase", "different confirmation"),
])
def test_registration_validation_precedes_storage(name, login, password, confirmation):
    def forbidden(): raise AssertionError("Invalid registration must not contact storage")
    with pytest.raises(ValueError):
        auth.register_account(name, login, password, confirmation, connection_factory=forbidden)


def test_account_persistence_duplicates_lockout_and_parameterization(account_store):
    factory, path, operations = account_store
    password = "a long private passphrase"
    identity = auth.register_account("Asha", " Asha@Example.com ", password, password, connection_factory=factory)
    assert identity == {"user_id": 1, "display_name": "Asha"}
    # A new connection reads the persisted salted hash, not a session-only account.
    db = sqlite3.connect(path)
    encoded = db.execute("SELECT password_hash FROM nutrition_users").fetchone()[0]
    db.close()
    assert password not in encoded and auth.verify_password(password, encoded)
    assert password.encode() not in path.read_bytes()
    with pytest.raises(auth.DuplicateAccount):
        auth.register_account("Other", "ASHA@example.COM", password, password, connection_factory=factory)
    now = datetime(2026, 11, 19, 12)
    assert auth.authenticate("asha@example.com", password, connection_factory=factory, now=now) == identity
    for _ in range(5):
        assert auth.authenticate("asha@example.com", "wrong long password", connection_factory=factory, now=now) is None
    assert auth.authenticate("asha@example.com", password, connection_factory=factory, now=now) is None
    assert auth.authenticate("asha@example.com", password, connection_factory=factory, now=now + timedelta(minutes=16)) == identity
    assert auth.authenticate("missing_user", password, connection_factory=factory, now=now) is None
    quote_identity = auth.register_account("O'Connor", "u'quote@example.com", password, password, connection_factory=factory)
    assert auth.authenticate("u'quote@example.com", password, connection_factory=factory, now=now) == quote_identity
    assert all(not statement.lstrip().upper().startswith(("CREATE", "ALTER", "DROP", "TRUNCATE", "DELETE")) for statement in operations)
    assert not any(password in statement for statement in operations)


def test_private_state_isolated_expired_and_cleared_on_logout():
    state = {}
    auth.start_session(state, {"user_id": 1, "display_name": "Asha"}, now=100)
    state["assessment"] = {"private": "Asha's profile"}
    state["recipe_results"] = {"private": "Asha's results"}
    assert auth.current_identity(state, now=101)["user_id"] == 1
    assert auth.current_identity({}, now=101) is None
    auth.start_session(state, {"user_id": 2, "display_name": "Ravi"}, now=102)
    assert "assessment" not in state and "recipe_results" not in state
    assert auth.current_identity(state, now=103)["user_id"] == 2
    state["assessment"] = "Ravi's profile"
    assert auth.current_identity(state, now=103 + auth.SESSION_SECONDS) is None and not state
    auth.start_session(state, {"user_id": 1, "display_name": "Asha"}, now=100)
    auth.end_session(state)
    assert not state


def test_storage_failure_never_creates_schema(monkeypatch):
    def absent(): raise ValueError("NUTRITION_DB_PASSWORD is not set")
    monkeypatch.setattr(auth, "get_connection", absent)
    with pytest.raises(auth.AccountStorageUnavailable):
        auth.authenticate("asha", "a long private passphrase")
    with pytest.raises(auth.AccountStorageUnavailable):
        auth.register_account("Asha", "asha", "a long private passphrase", "a long private passphrase")


def test_welcome_registration_login_logout_and_route_guard(account_store, monkeypatch):
    from streamlit.testing.v1 import AppTest
    factory, _, _ = account_store
    monkeypatch.setattr(auth, "get_connection", factory)
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app/streamlit_app.py", default_timeout=60).run()
    assert not app.exception and any(x.value == "Welcome to NutriPath" for x in app.header)
    assert any("data:image/svg+xml;base64," in x.proto.body for x in app.get("html"))
    assert not any(x.label == "Calculate My Nutrition Needs" for x in app.button)
    # Unknown/unauthenticated state cannot render a saved health assessment.
    app.session_state["assessment"] = {"private": "stale pre-login data"}
    app.run()
    assert "assessment" not in app.session_state
    def input_key(key): return app.text_input(key=key)
    input_key("_register_name").set_value("Asha")
    input_key("_register_id").set_value("asha")
    input_key("_register_password").set_value("a long private passphrase")
    input_key("_register_confirmation").set_value("not matching")
    next(x for x in app.button if x.label == "Create my account").click().run()
    assert not app.exception and any("do not match" in x.value for x in app.markdown)
    assert app.session_state["_register_password"] == "" and "auth_session" not in app.session_state
    input_key("_register_password").set_value("a long private passphrase")
    input_key("_register_confirmation").set_value("a long private passphrase")
    next(x for x in app.button if x.label == "Create my account").click().run()
    assert not app.exception and app.session_state["auth_session"]["user_id"] == 1
    assert app.session_state["page"] == "My Health & Nutrition"
    assert not any("data:image/svg+xml;base64," in x.proto.body for x in app.get("html"))
    assert not any(x.label == "Dietary preference" for x in app.selectbox)
    next(x for x in app.button if x.label == "Calculate My Nutrition Needs").click().run()
    assert not app.exception and "assessment" in app.session_state
    from src.nutrition.assistant_explanations import health_summary
    assert health_summary(app.session_state["assessment"]) in [x.value for x in app.markdown]
    next(x for x in app.button if x.label == "Next").click().run()
    assert app.session_state["page"] == "My Food & Recipes"
    app._page_hash = next(key for key, value in app._registered_pages.items() if value["page_name"] == "My Food & Recipes")
    next(x for x in app.button if x.label == "Log out").click().run()
    assert not app.exception and "auth_session" not in app.session_state and "assessment" not in app.session_state
    assert any(x.value == "Welcome to NutriPath" for x in app.header)
    assert any("data:image/svg+xml;base64," in x.proto.body for x in app.get("html"))
    input_key("_login_id").set_value("asha")
    input_key("_login_password").set_value("a long private passphrase")
    next(x for x in app.button if x.label == "Log in").click().run()
    assert not app.exception and app.session_state["auth_session"]["user_id"] == 1
    assert "assessment" not in app.session_state  # no health data from the old session

@pytest.mark.parametrize("engine,indexes", [
    ("MyISAM", [{"Key_name": "uq", "Non_unique": 0, "Seq_in_index": 1, "Column_name": "login_key", "Sub_part": None}]),
    ("InnoDB", []),
    ("InnoDB", [{"Key_name": "uq", "Non_unique": 0, "Seq_in_index": 1, "Column_name": "login_key", "Sub_part": 20}]),
    ("InnoDB", [{"Key_name": "uq", "Non_unique": 0, "Seq_in_index": 1, "Column_name": "login_key", "Sub_part": None}, {"Key_name": "uq", "Non_unique": 0, "Seq_in_index": 2, "Column_name": "display_name", "Sub_part": 10}]),
])
def test_incompatible_account_storage_fails_closed(engine, indexes):
    operations = []
    class Cursor:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def execute(self, sql, params=()):
            operations.append(sql)
            self.sql = sql
        def fetchall(self):
            if self.sql.startswith("SHOW COLUMNS"): return [{"Field": field} for field in auth.REQUIRED_FIELDS]
            if self.sql.startswith("SHOW TABLE STATUS"): return [{"Engine": engine}]
            return indexes
    class Connection:
        def cursor(self): return Cursor()
    with pytest.raises(auth.AccountStorageUnavailable) as caught:
        auth._check_schema(Connection())
    assert caught.value.reason == "setup"
    assert all(sql.startswith("SHOW ") for sql in operations)


@pytest.mark.parametrize("code,reason", [(1146, "setup"), (1142, "permissions"), (2003, "unavailable")])
def test_database_failures_do_not_expose_details(code, reason, caplog):
    sensitive = "SELECT password_hash FROM private_table; private-password /private/path"
    error = auth._storage_failure(pymysql.OperationalError(code, sensitive), "login")
    assert error.reason == reason
    assert sensitive not in str(error) and sensitive not in caplog.text
    assert str(code) in caplog.text


def test_approved_migration_is_additive_and_repeatable():
    sql = (Path(__file__).resolve().parents[1] / "sql/07_account_storage_PROPOSAL.sql").read_text()
    executable = "\n".join(line for line in sql.splitlines() if not line.lstrip().startswith("--"))
    statements = [part.strip() for part in executable.split(";") if part.strip()]
    creates = [part for part in statements if part.startswith("CREATE ")]
    assert len(creates) == 1
    assert creates[0].startswith("CREATE TABLE IF NOT EXISTS ai_nutrition_assistant.nutrition_users")
    assert "UNIQUE (login_key)" in creates[0] and "ENGINE=InnoDB" in creates[0]
    assert all(part.split()[0] in {"USE", "SELECT", "SHOW", "CREATE"} for part in statements)
