import json
import os
import re
import sys
from pathlib import Path
from copy import deepcopy
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.getenv("DIAGNOSE_DATA", ROOT / ".runtime")).resolve()
WIN = os.name == "nt"
NODE = ROOT / ".toolchain/node_modules" / ("node-win-x64/bin/node.exe" if WIN else "node-linux-x64/bin/node")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


class Settings:
    def __init__(self, path=None):
        self.demo = not path
        path = Path(path or ROOT/"examples/demo.json").resolve()
        self.cfg, self.base = read(path), path.parent
        self.prepare = self.base/self.cfg["preparation"]
        self.viewer = self.cfg.get("viewer", "")
        if self.viewer:
            v = urlparse(self.viewer)
            if v.scheme not in ("http","https") or not v.hostname or v.username:
                raise ValueError("invalid viewer origin")
        self.levels = read(ROOT/"diagnosis/profiles/levels.json")
        self.concurrency = int(self.cfg.get("concurrency",2))
        if not 1 <= self.concurrency <= 32:
            raise ValueError("invalid concurrency")
        for name, level in self.levels.items():
            level.update(self.cfg.get(name,{}).get("budget",{}))
            if any(type(x) is not int or x < 1 for x in level.values()):
                raise ValueError("invalid budget")
        self.env = {k:v for k,v in os.environ.items() if k.upper() in
                    {"PATH","SYSTEMROOT","WINDIR","TEMP","TMP","PATHEXT","COMSPEC","LANG","LD_LIBRARY_PATH"}}
        self.env["PYTHONUTF8"] = "1"
        key = self.cfg["provider"]["apiKeyEnv"]
        if not self.demo:
            endpoint = urlparse(self.cfg["provider"]["baseURL"])
            if endpoint.scheme not in ("http","https") or not endpoint.hostname:
                raise ValueError("explicit internal provider endpoint required")
            self.env[key] = os.environ[key]
            for name in self.cfg.get("passEnv",[]):
                self.env[name] = os.environ[name]
        else:
            self.env[key] = "synthetic"

    def profile(self, level, snapshot, run):
        cfg = deepcopy(self.cfg)
        extra = cfg.get(level,{})
        def paths(k):
            return [str((self.base/p).resolve()) for p in cfg.get(k,[])+extra.get(k,[])]
        servers = cfg["servers"] + extra.get("servers",[])
        sources = {}
        for server in servers:
            name = server["serverName"]
            if not re.fullmatch("[A-Za-z0-9_-]{1,32}", name) or "__" in name or name in sources:
                raise ValueError("invalid source")
            sources[name] = cfg["sources"][name]
            if sources[name]["kind"] not in ("execution","rule","history"):
                raise ValueError("invalid evidence type")
            if server["transport"] == "stdio":
                if server["command"] == "@python":
                    server["command"] = sys.executable
                    server["args"][0] = str((self.base/server["args"][0]).resolve())
                server.setdefault("env",{}).update(DIAGNOSE_SNAPSHOT=snapshot,DIAGNOSE_RUN=run)
            elif server["transport"] == "streamable-http":
                server.setdefault("headers",{}).update({"X-Diagnose-Snapshot":snapshot,"X-Diagnose-Run":run})
            else:
                raise ValueError("unknown transport")
        schema = read(ROOT/"diagnosis/schemas/report.json")
        prompt = (ROOT/"diagnosis/prompts/task.md").read_text("utf8")+json.dumps(schema,ensure_ascii=False)
        prompt += "\n本轮预算 "+str(self.levels[level]["steps"])+" 步。来源性质 "+json.dumps(
            {name:src["kind"] for name,src in sources.items()})
        for p in paths("prompts"):
            prompt += "\n"+Path(p).read_text("utf8")
        return dict(compaction=cfg.get("compaction",{}),pruner=cfg.get("pruner"),steps=self.levels[level]["steps"], skills=paths("skills"),servers=servers,
                    sources=sources,model=cfg["model"],provider=cfg["provider"],prompt=prompt)
