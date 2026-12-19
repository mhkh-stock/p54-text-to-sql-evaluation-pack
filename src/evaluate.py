"""Evaluation engine for P54 (SAMPLE): actually execute gold, candidate
and corrected SQL on SQLite and compare result sets.

Comparison: ordered rows, numeric tolerance 1e-6 relative, SHA-256 of
the normalised result, row/column shape diff, first differing row, and
max numeric delta when shapes match. Severity: correct / silently_wrong
(ran fine, wrong answer -- the dangerous kind) / loud_error (guard
reject or SQL error). No LLM was run: candidate SQL is hand-written in
src/questions.py to represent typical AI drafting errors.
"""
import csv
import hashlib
import json
import sqlite3
from pathlib import Path

from questions import QUESTIONS
from sql_guard import GuardReject, check

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "processed" / "karwan_SAMPLE.db"
ROW_CAP = 5000
INSTRUCTION_BUDGET = 2_000_000


def build_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = sqlite3.connect(DB_PATH)
    con.executescript((ROOT / "sql" / "00_schema.sql").read_text())
    for table in ["customers", "products", "orders", "order_items", "payments"]:
        with open(RAW / f"{table}_SAMPLE.csv", newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        cols = list(rows[0].keys())
        con.executemany(
            f"INSERT INTO {table} ({','.join(cols)}) "
            f"VALUES ({','.join('?' * len(cols))})",
            [[None if r[c] == "" else r[c] for c in cols] for r in rows])
    con.commit()
    con.close()
    return DB_PATH


def _authorizer(action, *_):
    allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ,
               sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_TRANSACTION}
    return sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY


def run_query(sql):
    """Guard-check then execute read-only. Returns (columns, rows)."""
    cleaned = check(sql)
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        con.set_authorizer(_authorizer)
        budget = [0]

        def progress():
            budget[0] += 1000
            return 1 if budget[0] > INSTRUCTION_BUDGET else 0

        con.set_progress_handler(progress, 1000)
        cur = con.execute(cleaned)
        columns = [d[0] for d in cur.description]
        rows = cur.fetchmany(ROW_CAP + 1)
        if len(rows) > ROW_CAP:
            raise GuardReject(f"result exceeds row cap {ROW_CAP}")
        return columns, [tuple(r) for r in rows]
    finally:
        con.close()


def _norm(value):
    if isinstance(value, float):
        return round(value, 6)
    return value


def result_hash(rows):
    payload = json.dumps([[_norm(v) for v in row] for row in rows],
                         default=str, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def compare(gold_rows, other_rows):
    """Ordered comparison with numeric tolerance."""
    same_shape = (len(gold_rows) == len(other_rows) and
                  all(len(g) == len(o) for g, o in zip(gold_rows, other_rows)))
    max_delta = None
    first_diff = None
    equal = same_shape
    if same_shape:
        deltas = []
        for i, (g, o) in enumerate(zip(gold_rows, other_rows)):
            for gv, ov in zip(g, o):
                if isinstance(gv, (int, float)) and isinstance(ov, (int, float)):
                    deltas.append(abs(float(gv) - float(ov)))
                    if abs(float(gv) - float(ov)) > max(1e-6, abs(float(gv)) * 1e-9):
                        equal = False
                        if first_diff is None:
                            first_diff = i
                elif gv != ov:
                    equal = False
                    if first_diff is None:
                        first_diff = i
        max_delta = max(deltas) if deltas else 0.0
    else:
        for i, (g, o) in enumerate(zip(gold_rows, other_rows)):
            if [_norm(v) for v in g] != [_norm(v) for v in o]:
                first_diff = i
                break
        if first_diff is None and len(gold_rows) != len(other_rows):
            first_diff = min(len(gold_rows), len(other_rows))
    return {"equal": equal, "same_shape": same_shape,
            "gold_rows": len(gold_rows), "other_rows": len(other_rows),
            "max_numeric_delta": max_delta, "first_diff_row": first_diff}


def evaluate_all():
    results = []
    for q in QUESTIONS:
        gold_cols, gold_rows = run_query(q["gold_sql"])
        entry = {
            "question_id": q["id"], "question": q["question"],
            "defect_category": q["defect_category"],
            "gold_rows": len(gold_rows), "gold_hash": result_hash(gold_rows),
            "gold_first_row": [str(v) for v in gold_rows[0]] if gold_rows else [],
        }
        # Candidate: guard + execute; classify.
        try:
            _, cand_rows = run_query(q["candidate_sql"])
            cmp_ = compare(gold_rows, cand_rows)
            entry.update({
                "candidate_rows": len(cand_rows),
                "candidate_hash": result_hash(cand_rows),
                "candidate_verdict": "pass" if cmp_["equal"] else "fail",
                "severity": "correct" if cmp_["equal"] else "silently_wrong",
                "failure_mode": ("none" if cmp_["equal"] else
                                 "empty_result" if not cand_rows and gold_rows
                                 else "wrong_values"),
                "max_numeric_delta": cmp_["max_numeric_delta"],
                "first_diff_row": cmp_["first_diff_row"],
                "candidate_error": "",
            })
            # Scalar % error where both are single numbers.
            if (len(gold_rows) == 1 and len(cand_rows) == 1
                    and len(gold_rows[0]) == 1 and len(cand_rows[0]) == 1
                    and isinstance(gold_rows[0][0], (int, float))
                    and isinstance(cand_rows[0][0], (int, float))
                    and gold_rows[0][0] != 0):
                entry["scalar_pct_error"] = round(
                    abs(cand_rows[0][0] - gold_rows[0][0])
                    / abs(gold_rows[0][0]) * 100, 2)
            else:
                entry["scalar_pct_error"] = None
        except (GuardReject, sqlite3.Error) as exc:
            entry.update({
                "candidate_rows": None, "candidate_hash": "",
                "candidate_verdict": "fail", "severity": "loud_error",
                "failure_mode": "error", "max_numeric_delta": None,
                "first_diff_row": None, "candidate_error": str(exc),
                "scalar_pct_error": None,
            })
        # Corrected: must reproduce gold exactly.
        _, corr_rows = run_query(q["corrected_sql"])
        entry["corrected_verdict"] = (
            "pass" if compare(gold_rows, corr_rows)["equal"] else "fail")
        entry["corrected_hash"] = result_hash(corr_rows)
        results.append(entry)
    return results


if __name__ == "__main__":
    build_db()
    for r in evaluate_all():
        print(r["question_id"], r["defect_category"], r["candidate_verdict"],
              r["severity"], r["corrected_verdict"],
              r["scalar_pct_error"], r["candidate_error"][:60])
