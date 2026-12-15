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
    result = module.prepare(json.load(sys.stdin))
print(json.dumps(result,allow_nan=False))
