"""Offline fixture. Never open paths or URLs supplied by web users."""
def prepare(row):
    ref = row.get("dm_log_path") or row.get("dm_log_url", "")
    for n in range(1, 9):
        if ref in (f"synthetic/{n}", f"https://example.invalid/{n}"):
            return {"snapshot": f"fixture-v1-{n}", "context": "合成设备快照，亮度与音量分属两个服务。"}
    raise ValueError("unknown_fixture")
