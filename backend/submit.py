"""Validate a candidate against the exact observation stream of its worker."""
import json
import sys
from pathlib import Path

from .report import accept, observation


def main():
    submission = json.load(sys.stdin)
    snapshot = submission["snapshot"]
    history = []
    try:
        path = Path(sys.argv[1])
        if path.exists():
            with path.open(encoding="utf8") as stream:
                for line in stream:
                    event = json.loads(line)
                    if event.get("phase") != "started":
                        history.append(observation(event, snapshot, history))
        status, report = accept(submission["report"], history, snapshot, submission["catalog"], submission.get("validationFeedback"))
    except ValueError as exc:
        result = {"error": str(exc)}
    else:
        result = {"status": status, "report": report}
    print(json.dumps(result, ensure_ascii=True, allow_nan=False))


if __name__ == "__main__":
    main()
