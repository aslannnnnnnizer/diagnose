"""Input parsing and verdict formatting shared by the batch service."""

import json


def parse_lines(lines):
    ids = set()
    count = 0
    for line, text in enumerate(lines, 1):
        if not text.strip():
            continue
        count += 1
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
            yield line, json.dumps(row), "pending"
        except (ValueError, TypeError, RecursionError):
            yield line, json.dumps(dict(id=f"line-{line}", query="无效样本", verdict="")), "invalid_row"
    if not count:
        raise ValueError("empty batch")


def parse(raw):
    return list(parse_lines(raw.decode("utf-8-sig").splitlines()))


def verdict_text(value):
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2)
