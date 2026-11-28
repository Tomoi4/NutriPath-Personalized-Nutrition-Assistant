"""Account authentication against explicitly approved MySQL storage.

No function creates/migrates tables. Session state is server-owned and cleared
when the authenticated identity changes. Health profiles are not persisted here.
"""
import base64
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import hashlib
import hmac
import math
import logging
import re
import secrets
import time
import unicodedata

import pymysql
from src.nutrition.database import get_connection

LOGGER = logging.getLogger(__name__)
ITERATIONS = 600_000
SESSION_SECONDS = 30 * 60
LOCK_SECONDS = 15 * 60
MAX_FAILURES = 5
TABLE = "nutrition_users"
REQUIRED_FIELDS = {"user_id", "display_name", "login_key", "password_hash", "failed_attempts", "locked_until", "created_at"}


class AccountStorageUnavailable(RuntimeError):
    def __init__(self, message, *, reason="unavailable"):
        super().__init__(message)
        self.reason = reason


class DuplicateAccount(ValueError):
    pass


def normalize_login(value):
    if not isinstance(value, str):
        raise ValueError("Enter your email or username.")
    key = unicodedata.normalize("NFKC", value).strip().casefold()
    if len(key) > 254 or not key.isascii():
        raise ValueError("Use an email address or an ASCII username of 3-64 characters.")
    if "@" in key:
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", key):
            raise ValueError("Enter a valid email address.")
    elif not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{2,63}", key):
        raise ValueError("Use 3-64 letters, numbers, dots, underscores or hyphens for your username.")
    return key


def validate_registration(display_name, login, password, confirmation):
    if not isinstance(display_name, str):
        raise ValueError("Enter your display name.")
    name = display_name.strip()
    if not 1 <= len(name) <= 80 or any(unicodedata.category(c).startswith("C") for c in name):
        raise ValueError("Use a display name of 1-80 visible characters.")
    key = normalize_login(login)
    if not isinstance(password, str) or not 15 <= len(password) <= 128:
        raise ValueError("Use a password of 15-128 characters. Spaces are welcome.")
    if password != confirmation:
        raise ValueError("The two passwords do not match.")
    return name, key


def hash_password(password):
    if not isinstance(password, str) or not 1 <= len(password) <= 128:
        raise ValueError("Invalid password length.")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS, dklen=32)
    return "$".join(("pbkdf2_sha256", str(ITERATIONS), base64.b64encode(salt).decode("ascii"), base64.b64encode(digest).decode("ascii")))


def verify_password(password, encoded):
    if not isinstance(password, str) or not 1 <= len(password) <= 128 or not isinstance(encoded, str):
        return False
    try:
        algorithm, iterations, salt, digest = encoded.split("$")
        if algorithm != "pbkdf2_sha256" or int(iterations) != ITERATIONS:
            return False
        salt = base64.b64decode(salt, validate=True)
        expected = base64.b64decode(digest, validate=True)
        if len(salt) != 16 or len(expected) != 32:
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS, dklen=32)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


@lru_cache(maxsize=1)
def _dummy_hash():
    return hash_password(secrets.token_urlsafe(32))


def _storage_failure(error, operation):
    code = error.args[0] if error.args and isinstance(error.args[0], int) else None
    LOGGER.warning("Account operation unavailable: operation=%s error_type=%s mysql_code=%s", operation, type(error).__name__, code)
    if code in (1146, 1054):
        return AccountStorageUnavailable("Account setup is incomplete. Please contact the administrator.", reason="setup")
    if code in (1044, 1045, 1142, 1143):
        return AccountStorageUnavailable("Account database access is not ready. Please contact the administrator.", reason="permissions")
    return AccountStorageUnavailable("The account service is temporarily unavailable. Please try again later or contact the administrator.", reason="unavailable")


def _open(connection_factory):
    try:
        connection = (connection_factory or get_connection)()
    except ValueError as error:
        LOGGER.warning("Account database connection is not configured: %s", type(error).__name__)
        raise AccountStorageUnavailable("The account connection is not configured. Please contact the administrator.", reason="configuration") from error
    except pymysql.MySQLError as error:
        raise _storage_failure(error, "connect") from error
    if connection is None:
        raise AccountStorageUnavailable("The account service is temporarily unavailable. Please contact the administrator.")
    return connection


def _check_schema(connection):
    with connection.cursor() as cursor:
        cursor.execute("SHOW COLUMNS FROM nutrition_users")
        fields = {row["Field"] for row in cursor.fetchall()}
        cursor.execute("SHOW TABLE STATUS LIKE %s", (TABLE,))
        status = cursor.fetchall()
        cursor.execute("SHOW INDEX FROM nutrition_users")
        index_rows = cursor.fetchall()
    indexes = {}
    for row in index_rows:
        if int(row["Non_unique"]) == 0:
            indexes.setdefault(row["Key_name"], []).append((int(row["Seq_in_index"]), row["Column_name"], row.get("Sub_part")))
    unique_login = any(sorted(columns) == [(1, "login_key", None)] for columns in indexes.values())
    if not REQUIRED_FIELDS <= fields or len(status) != 1 or status[0].get("Engine", "").lower() != "innodb" or not unique_login:
        LOGGER.warning("Account schema is incompatible with required fields, transaction engine or unique identifier constraint")
        raise AccountStorageUnavailable("Account setup is incomplete. Please contact the administrator.", reason="setup")


def register_account(display_name, login, password, confirmation, *, connection_factory=None):
    name, key = validate_registration(display_name, login, password, confirmation)
    connection = _open(connection_factory)
    try:
        _check_schema(connection)
        connection.begin()
        with connection.cursor() as cursor:
            cursor.execute("SELECT user_id FROM nutrition_users WHERE login_key = %s", (key,))
            if cursor.fetchone() is not None:
                raise DuplicateAccount("An account with that email or username already exists.")
            encoded = hash_password(password)
            cursor.execute("INSERT INTO nutrition_users (display_name, login_key, password_hash) VALUES (%s, %s, %s)", (name, key, encoded))
            identity = dict(user_id=int(cursor.lastrowid), display_name=name)
        connection.commit()
        return identity
    except pymysql.IntegrityError as error:
        connection.rollback()
        if error.args and error.args[0] == 1062:
            raise DuplicateAccount("An account with that email or username already exists.") from error
        raise _storage_failure(error, "register") from error
    except pymysql.MySQLError as error:
        connection.rollback()
        raise _storage_failure(error, "register") from error
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def authenticate(login, password, *, connection_factory=None, now=None):
    try:
        key = normalize_login(login)
    except ValueError:
        verify_password(password, _dummy_hash())
        return None
    if not isinstance(password, str) or not 1 <= len(password) <= 128:
        return None
    current = now or datetime.now(timezone.utc).replace(tzinfo=None)
    connection = _open(connection_factory)
    try:
        _check_schema(connection)
        connection.begin()
        with connection.cursor() as cursor:
            cursor.execute("SELECT user_id, display_name, password_hash, failed_attempts, locked_until FROM nutrition_users WHERE login_key = %s FOR UPDATE", (key,))
            row = cursor.fetchone()
            if row is None:
                verify_password(password, _dummy_hash())
                connection.commit()
                return None
            locked = row["locked_until"]
            if isinstance(locked, str):
                locked = datetime.fromisoformat(locked)
            if locked and locked > current:
                verify_password(password, _dummy_hash())
                connection.commit()
                return None
            if not verify_password(password, row["password_hash"]):
                failures = (0 if locked else int(row["failed_attempts"])) + 1
                until = current + timedelta(seconds=LOCK_SECONDS) if failures >= MAX_FAILURES else None
                cursor.execute("UPDATE nutrition_users SET failed_attempts = %s, locked_until = %s WHERE user_id = %s", (failures, until, row["user_id"]))
                connection.commit()
                return None
            cursor.execute("UPDATE nutrition_users SET failed_attempts = 0, locked_until = NULL WHERE user_id = %s", (row["user_id"],))
        connection.commit()
        return dict(user_id=int(row["user_id"]), display_name=row["display_name"])
    except pymysql.MySQLError as error:
        connection.rollback()
        raise _storage_failure(error, "login") from error
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def end_session(state):
    for key in list(state):
        del state[key]


def start_session(state, identity, *, now=None):
    if not isinstance(identity, dict) or not isinstance(identity.get("user_id"), int) or identity["user_id"] <= 0 or not isinstance(identity.get("display_name"), str):
        raise ValueError("A verified account identity is required.")
    end_session(state)
    state["auth_session"] = {**identity, "last_active": time.time() if now is None else now}
    state["just_signed_in"] = True


def current_identity(state, *, now=None):
    session = state.get("auth_session")
    if not isinstance(session, dict) or not isinstance(session.get("user_id"), int) or session["user_id"] <= 0 or not isinstance(session.get("display_name"), str):
        return None
    current = time.time() if now is None else now
    last = session.get("last_active")
    if not isinstance(last, (int, float)) or not math.isfinite(last) or not math.isfinite(current) or current < last or current - last >= SESSION_SECONDS:
        end_session(state)
        return None
    session["last_active"] = current
    return dict(user_id=session["user_id"], display_name=session["display_name"])
