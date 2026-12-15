"""Copy to the private repository as prepare.py and supply the imported functions."""
from internal_trace import allowed_file, download_checked, validate_and_freeze


def prepare(row):
    # allowed_file enforces trusted roots and actual sample binding on the server.
    path = allowed_file(row.get("dm_log_path"))
    if path is None:
        if not row.get("dm_log_url"):
            return {"error":"not_found"}
        path = download_checked(row["dm_log_url"])
        if path is None:
            return {"error":"download_failed"}
    snapshot = validate_and_freeze(path,row)
    if not snapshot:
        return {"error":"mismatch"}
    return {"snapshot":snapshot.id,"context":snapshot.safe_description}
