"""Read-only SQL safety guard for candidate queries (P54, SAMPLE).

Every candidate query passes through this guard before execution, the
same way an AI-drafted query should be gated before it touches a real
database. The guard is deliberately conservative: a query it cannot
prove read-only is rejected, never executed "to see what happens".

Rejected: anything that is not a single SELECT / WITH...SELECT,
multi-statements, comments (a classic smuggling route), DML/DDL and
admin keywords, sqlite system tables, load_extension, ATTACH/PRAGMA.
String literals are stripped before keyword scanning so a legitimate
filter like status = 'completed' can never false-positive, while a
keyword hidden inside a literal cannot smuggle either (it is inert).

Second layer: evaluate.py opens SQLite read-only (mode=ro) and installs
an authorizer that denies every write action, plus a row cap and a
progress-handler instruction budget. The guard is the first line, not
the only line. Honest limit: this is a review gate for drafted
analytics SQL, not a substitute for database-level read-only roles.
"""
import re

FORBIDDEN = {
    "insert", "update", "delete", "drop", "alter", "create", "replace",
    "truncate", "pragma", "attach", "detach", "vacuum", "reindex",
    "grant", "revoke", "load_extension", "readfile", "writefile",
    "sqlite_master", "sqlite_schema", "sqlite_sequence", "sqlite_stat1",
}


class GuardReject(Exception):
    """Raised when a candidate query fails the read-only guard."""


def _strip_literals(sql):
    return re.sub(r"'(?:[^']|'')*'", "''", sql)


def check(sql):
    """Return the cleaned single statement, or raise GuardReject."""
    if not isinstance(sql, str) or not sql.strip():
        raise GuardReject("empty query")
    if "--" in sql or "/*" in sql or "*/" in sql:
        raise GuardReject("comments are not allowed in candidate SQL")
    stripped = _strip_literals(sql).strip()
    # One optional trailing semicolon; any other semicolon = multi-statement.
    body = stripped[:-1].strip() if stripped.endswith(";") else stripped
    if ";" in body:
        raise GuardReject("multiple statements are not allowed")
    words = re.findall(r"[a-z_][a-z0-9_]*", body.lower())
    if not words or words[0] not in ("select", "with"):
        raise GuardReject("only SELECT / WITH ... SELECT queries are allowed")
    if words[0] == "with" and "select" not in words:
        raise GuardReject("WITH must end in a SELECT")
    bad = [w for w in words if w in FORBIDDEN]
    if bad:
        raise GuardReject(f"forbidden keyword: {bad[0]}")
    if re.search(r"\bsqlite_\w+", body.lower()):
        raise GuardReject("sqlite system tables are not allowed")
    return sql.strip().rstrip(";").strip()
