"""Isolate the trusted Python preparation module from the product process."""
import contextlib
import importlib
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
sys.path.insert(0,str(path.parent))
with contextlib.redirect_stdout(sys.stderr):
    module = importlib.import_module(path.stem)
    row = json.load(sys.stdin)
    presenter = getattr(module, "present_verdict", None)
    try:
        verdict_view = presenter(row) if presenter else None
        json.dumps(verdict_view, allow_nan=False).encode("utf8")
    except Exception:
        verdict_view = None
    result = module.prepare(row)
    if isinstance(result, dict) and verdict_view is not None:
        result = dict(result, verdictView=verdict_view)
print(json.dumps(result,allow_nan=False))
