"""Input parsing and verdict formatting shared by the batch service."""

import json


def parse(raw):
    rows, ids = [], set()
    for line, text in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
        if not text.strip():
            continue
        try:
            row = json.loads(text)
            if not isinstance(row, dict):
                raise ValueError()
            json.dumps(row, ensure_ascii=False, allow_nan=False).encode()
            if type(row.get("id")) not in (str, int):
                raise ValueError()
            row["id"] = str(row["id"])
            verdict = row.get("verdict")
            if (row["id"] in ids or not all(isinstance(row.get(k), str) and row[k].strip() for k in ("id", "query"))
                    or not ((isinstance(verdict, str) and verdict.strip()) or isinstance(verdict, dict) and verdict)):
                raise ValueError()
            ids.add(row["id"])
            rows.append((line, json.dumps(row), "pending"))
        except (ValueError, TypeError, RecursionError):
            rows.append((line, json.dumps(dict(id=f"line-{line}", query="无效样本", verdict="")), "invalid_row"))
    if not 1 <= len(rows) <= 500:
        raise ValueError("row count")
    return rows


def verdict_text(value):
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2)
