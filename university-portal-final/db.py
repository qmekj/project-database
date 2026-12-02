"""
db.py - MySQL connection helper for the University Management System.

* Reads connection settings from the environment / `.env`:
    DB_HOST     (fallback: MYSQLHOST)        DB_PORT (fallback: MYSQLPORT)
    DB_USER     (fallback: MYSQLUSER)        DB_PASSWORD (fallback: MYSQLPASSWORD)
    DB_NAME     (fallback: MYSQLDATABASE)
  The MYSQL* names are the variables Railway's MySQL plugin injects automatically.
* Uses a lazily-created connection pool (mysql-connector-python).
* `ensure_schema()` bootstraps an empty database from the SQL dump on first start.
* Every helper takes parameterised SQL (`%s` placeholders) - never format user input into SQL.
"""
import logging
import os
import re
import time
from contextlib import contextmanager

import mysql.connector
from mysql.connector import pooling
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# .env is optional (local dev). Real environment variables (e.g. on Railway) always win.
load_dotenv(os.path.join(BASE_DIR, ".env"))

log = logging.getLogger("university.db")


def _env(*names, default=None):
    """Return the first non-empty environment variable among `names`."""
    for name in names:
        value = os.getenv(name)
        if value is not None and value.strip() != "":
            return value.strip()
    return default


DB_CONFIG = {
    "host": _env("DB_HOST", "MYSQLHOST", default="localhost"),
    "port": int(_env("DB_PORT", "MYSQLPORT", default="3306")),
    "user": _env("DB_USER", "MYSQLUSER", default="root"),
    "password": _env("DB_PASSWORD", "MYSQLPASSWORD", default=""),
    "database": _env("DB_NAME", "MYSQLDATABASE", default="universitydb"),
    "charset": "utf8mb4",
    "collation": "utf8mb4_0900_ai_ci",
    # Reads run in autocommit mode (always see fresh data);
    # writes explicitly open a transaction via `transaction()`.
    "autocommit": True,
}

_pool = None


def get_pool():
    """Create the pool on first use so the app can start even if MySQL is briefly down."""
    global _pool
    if _pool is None:
        _pool = pooling.MySQLConnectionPool(
            pool_name="university_pool",
            pool_size=max(1, min(32, int(os.getenv("DB_POOL_SIZE", "10")))),
            pool_reset_session=True,
            **DB_CONFIG,
        )
    return _pool


def get_connection():
    return get_pool().get_connection()


def query(sql, params=None, one=False):
    """Run a SELECT and return a list of dict rows (or a single dict / None when one=True)."""
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True, buffered=True)
        try:
            cur.execute(sql, tuple(params or ()))
            rows = cur.fetchall()
        finally:
            cur.close()
    finally:
        conn.close()  # returns the connection to the pool
    if one:
        return rows[0] if rows else None
    return rows


def scalar(sql, params=None, default=0):
    """Return the first column of the first row."""
    row = query(sql, params, one=True)
    if not row:
        return default
    value = next(iter(row.values()))
    return default if value is None else value


@contextmanager
def transaction():
    """
    Yield a dictionary cursor inside an explicit transaction.
    Commits on success, rolls back on ANY exception (and re-raises it).
    """
    conn = get_connection()
    cur = None
    try:
        conn.start_transaction()
        cur = conn.cursor(dictionary=True, buffered=True)
        yield cur
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except mysql.connector.Error:
            pass
        raise
    finally:
        if cur is not None:
            cur.close()
        conn.close()


def execute(sql, params=None):
    """Run a single INSERT/UPDATE/DELETE in its own transaction. Returns (lastrowid, rowcount)."""
    with transaction() as cur:
        cur.execute(sql, tuple(params or ()))
        return cur.lastrowid, cur.rowcount


def next_id(cur, table, column):
    """
    Compute COALESCE(MAX(id), 0) + 1 for tables WITHOUT AUTO_INCREMENT.
    `table`/`column` come only from trusted code configuration (never from user input).
    Runs inside the caller's transaction with a locking read to avoid races.
    """
    cur.execute(f"SELECT COALESCE(MAX(`{column}`), 0) + 1 AS next_id FROM `{table}` FOR UPDATE")
    return int(cur.fetchone()["next_id"])


def check_connection():
    """Return (ok, message) - used at startup and by the /health endpoint."""
    try:
        row = query("SELECT DATABASE() AS db, VERSION() AS version", one=True)
        return True, f"Connected to '{row['db']}' (MySQL {row['version']})"
    except mysql.connector.Error as exc:
        return False, f"Database connection failed: {exc}"



# =============================================================================
# Zero-touch database bootstrap (Railway / fresh MySQL)
# =============================================================================
# Looked up in this order; DB_INIT_SQL may point to a custom dump.
INIT_SQL_CANDIDATES = ["universitydb_backup 2.sql", "universitydb_backup.sql"]
_INIT_LOCK_NAME = "university_portal_schema_init"


def find_init_sql():
    """Return the path of the SQL dump used to initialise an empty database (or None)."""
    custom = _env("DB_INIT_SQL")
    candidates = ([custom] if custom else []) + INIT_SQL_CANDIDATES
    for name in candidates:
        path = name if os.path.isabs(name) else os.path.join(BASE_DIR, name)
        if os.path.isfile(path):
            return path
    return None


def split_sql_statements(sql_text):
    """
    Split a mysqldump file into statements on `;`, correctly ignoring semicolons inside
    quoted strings / identifiers, and dropping `-- `, `#` and `/* ... */` comments
    (mysqldump's `/*!40101 SET ... */;` version comments become empty and are skipped).
    """
    statements, buf, quote = [], [], None
    i, n = 0, len(sql_text)
    while i < n:
        ch = sql_text[i]
        if quote:                                   # inside '...', "..." or `...`
            buf.append(ch)
            if ch == "\\" and quote != "`" and i + 1 < n:
                buf.append(sql_text[i + 1])
                i += 2
                continue
            if ch == quote:
                if i + 1 < n and sql_text[i + 1] == quote:   # doubled quote = escaped quote
                    buf.append(sql_text[i + 1])
                    i += 2
                    continue
                quote = None
            i += 1
            continue
        if ch in ("'", '"', "`"):
            quote = ch
            buf.append(ch)
            i += 1
            continue
        if (ch == "-" and sql_text.startswith("--", i) and (i + 2 >= n or sql_text[i + 2] in " \t\r\n")) or ch == "#":
            end = sql_text.find("\n", i)
            i = n if end == -1 else end + 1
            buf.append("\n")
            continue
        if sql_text.startswith("/*", i):
            end = sql_text.find("*/", i + 2)
            i = n if end == -1 else end + 2
            buf.append(" ")
            continue
        if ch == ";":
            stmt = "".join(buf).strip()
            if stmt:
                statements.append(stmt)
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


def load_init_statements(path):
    """Keep only the CREATE TABLE and INSERT INTO statements, made safe to re-run."""
    with open(path, "r", encoding="utf-8-sig") as fh:
        text = fh.read()
    keep = []
    for stmt in split_sql_statements(text):
        if re.match(r"CREATE\s+TABLE\b", stmt, re.I):
            keep.append(re.sub(r"^CREATE\s+TABLE\s+(?!IF\s+NOT\s+EXISTS)", "CREATE TABLE IF NOT EXISTS ",
                               stmt, count=1, flags=re.I))
        elif re.match(r"INSERT\s+INTO\b", stmt, re.I):
            # IGNORE lets a half-finished previous bootstrap be completed without duplicate-key errors.
            keep.append(re.sub(r"^INSERT\s+INTO", "INSERT IGNORE INTO", stmt, count=1, flags=re.I))
    return keep


def _raw_connect(with_database=True):
    cfg = dict(DB_CONFIG)
    if not with_database:
        cfg.pop("database", None)
    return mysql.connector.connect(connection_timeout=10, **cfg)


def _create_database_if_missing():
    """Local/self-hosted MySQL: create the schema if it does not exist (Railway already provides one)."""
    name = DB_CONFIG["database"]
    try:
        conn = _raw_connect(with_database=False)
    except mysql.connector.Error:
        return
    try:
        cur = conn.cursor()
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{name.replace('`', '``')}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")
        cur.close()
    except mysql.connector.Error as exc:            # no privilege -> the schema must already exist
        log.info("CREATE DATABASE skipped: %s", exc)
    finally:
        conn.close()


def initialize_database(conn, path):
    """Run the dump's CREATE TABLE / INSERT INTO statements with FK checks disabled."""
    statements = load_init_statements(path)
    cur = conn.cursor()
    try:
        cur.execute("SET NAMES utf8mb4")
        cur.execute("SET FOREIGN_KEY_CHECKS=0")
        for stmt in statements:
            cur.execute(stmt)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        try:
            cur.execute("SET FOREIGN_KEY_CHECKS=1")
        finally:
            cur.close()
    return len(statements)


def _users_table_exists(cur):
    cur.execute("SELECT COUNT(*) FROM information_schema.TABLES "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'users'")
    return cur.fetchone()[0] > 0


def ensure_schema(retries=None, delay=3.0):
    """
    Called once at app startup. If the `users` table is missing, initialise the database from
    the SQL dump. Safe with several gunicorn workers (serialised with MySQL GET_LOCK).
    Retries while the database is still starting (common on first Railway deploy).
    Returns (ok, message); never raises.
    """
    if _env("DB_AUTO_INIT", default="1").lower() in ("0", "false", "no", "off"):
        return True, "Automatic schema initialisation disabled (DB_AUTO_INIT=0)."
    retries = int(_env("DB_CONNECT_RETRIES", default="10")) if retries is None else retries
    last_error = None
    for attempt in range(1, max(1, retries) + 1):
        try:
            _create_database_if_missing()
            conn = _raw_connect()
            try:
                cur = conn.cursor(buffered=True)
                cur.execute("SELECT GET_LOCK(%s, 120)", (_INIT_LOCK_NAME,))
                try:
                    if _users_table_exists(cur):
                        return True, "Schema present ('users' table found) - no initialisation needed."
                    path = find_init_sql()
                    if not path:
                        return False, ("'users' table is missing and no SQL dump was found "
                                       f"(looked for: {', '.join(INIT_SQL_CANDIDATES)}).")
                    log.warning("'users' table not found - initialising database from %s", os.path.basename(path))
                    count = initialize_database(conn, path)
                    if not _users_table_exists(cur):
                        return False, "Initialisation finished but the 'users' table is still missing."
                    return True, f"Database initialised from '{os.path.basename(path)}' ({count} statements)."
                finally:
                    cur.execute("SELECT RELEASE_LOCK(%s)", (_INIT_LOCK_NAME,))
                    cur.close()
            finally:
                conn.close()
        except mysql.connector.Error as exc:
            last_error = exc
            # Connection-level problems are worth retrying; SQL errors in the dump are not.
            if getattr(exc, "errno", None) not in (2003, 2005, 2006, 2013, 2055, 1040, 1049, 1205) \
                    and not isinstance(exc, mysql.connector.InterfaceError):
                break
            if attempt < retries:
                log.warning("Database not ready (attempt %s/%s): %s", attempt, retries, exc)
                time.sleep(delay)
    return False, f"Schema check/initialisation failed: {last_error}"
