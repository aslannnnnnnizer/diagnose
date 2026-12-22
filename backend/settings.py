import json
import os
import re
import sys
from hashlib import sha256
from pathlib import Path
from copy import deepcopy
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.getenv("DIAGNOSE_DATA", ROOT / ".runtime")).resolve()
WIN = os.name == "nt"
NODE = ROOT / ".toolchain/node_modules" / ("node-win-x64/bin/node.exe" if WIN else "node-linux-x64/bin/node")
DEFAULT_VALIDATION_FEEDBACK = {"maxIssues": 30, "maxFeedbackChars": 12000}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


class ModelUnavailable(ValueError):
    pass


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def connection_revision(profile, model):
    wire = {name: value for name, value in profile.items() if name not in ("displayName", "models")}
    selected = next(entry for entry in profile["models"] if entry["id"] == model)
    return fingerprint(dict(wire, model={key:value for key,value in selected.items() if key != "name"}))


def credential_name(provider):
    if not isinstance(provider.get("apiKeyEnv"), str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", provider["apiKeyEnv"]):
        raise ValueError("invalid apiKeyEnv")
    return provider["apiKeyEnv"]


def positive(value, name, *, unlimited=False):
    if unlimited and value is None:
        return value
    if type(value) is not int or value < 1:
        raise ValueError(f"invalid {name}")
    return value


def configured_budget(defaults, overrides):
    if not isinstance(overrides, dict) or set(overrides) - {"steps", "seconds"}:
        raise ValueError("invalid budget")
    return {key: positive(overrides.get(key, defaults[key]), key, unlimited=True)
            for key in ("steps", "seconds")}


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
        builtin = read(ROOT/"diagnosis/profiles/levels.json")
        directory = self.cfg.get("levels", {name: {} for name in builtin})
        if not isinstance(directory, dict) or not directory:
            raise ValueError("configure at least one investigation level")
        self.levels, self.level_info = {}, {}
        for name, entry in directory.items():
            if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name) or not isinstance(entry, dict):
                raise ValueError("invalid investigation level")
            legacy = self.cfg.get(name, {})
            if not isinstance(legacy, dict):
                raise ValueError("invalid investigation level configuration")
            defaults = builtin.get(name, builtin["basic"])
            budget = configured_budget({k: defaults[k] for k in ("steps", "seconds")}, legacy.get("budget", {}))
            self.levels[name] = configured_budget(budget, entry.get("budget", {}))
            label = entry.get("label", defaults.get("label") if name in builtin else name)
            description = entry.get("description", defaults.get("description", "") if name in builtin else "")
            if not isinstance(label, str) or not label.strip() or not isinstance(description, str):
                raise ValueError("invalid investigation level label")
            self.level_info[name] = dict(id=name, label=label, description=description)
        # A deployment may hide a built-in level from the workbench without
        # making previously saved batches of that level unrecoverable.
        for name, defaults in builtin.items():
            if name not in self.levels:
                self.levels[name] = configured_budget(
                    {k: defaults[k] for k in ("steps", "seconds")}, self.cfg.get(name, {}).get("budget", {}))
        self.default_level = self.cfg.get("defaultLevel", "basic" if "basic" in self.level_info else next(iter(self.level_info)))
        if self.default_level not in self.level_info:
            raise ValueError("invalid defaultLevel")
        self.concurrency = positive(self.cfg.get("concurrency", 8), "concurrency")
        self.max_upload_bytes = positive(self.cfg.get("maxUploadBytes"), "maxUploadBytes", unlimited=True)
        workbench = self.cfg.get("workbench", {})
        self.page_size = positive(workbench.get("pageSize", 200), "workbench.pageSize")
        self.poll_interval = positive(workbench.get("pollIntervalMs", 2000), "workbench.pollIntervalMs")
        self.busy_timeout = positive(self.cfg.get("database", {}).get("busyTimeoutSeconds", 30), "database.busyTimeoutSeconds")
        self.runtime_options()
        self.env = {k:v for k,v in os.environ.items() if k.upper() in
                    {"PATH","SYSTEMROOT","WINDIR","TEMP","TMP","PATHEXT","COMSPEC","LANG","LD_LIBRARY_PATH"}}
        self.env["PYTHONUTF8"] = "1"
        self.display_name = self.cfg.get("displayName", "Diagnose")
        if not isinstance(self.display_name, str) or not self.display_name.strip() or len(self.display_name) > 120:
            raise ValueError("invalid displayName")
        if self.cfg.get("investigationDeclarations", "observe") not in ("off", "observe", "enforce"):
            raise ValueError("investigationDeclarations must be off, observe or enforce")
        for name in self.cfg.get("passEnv", []):
            self.env[name] = os.environ[name]
        if not isinstance(self.providers, dict) or not self.providers:
            raise ValueError("configure at least one provider")
        for name, provider in self.providers.items():
            if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", name):
                raise ValueError("invalid provider id")
            if not isinstance(provider, dict):
                raise ValueError("invalid provider configuration")
            credential_name(provider)
            if "baseURL" in provider:
                endpoint = urlparse(provider["baseURL"])
                if endpoint.scheme not in ("http", "https") or not endpoint.hostname or endpoint.username is not None:
                    raise ValueError("invalid provider endpoint")
            models = provider.get("models")
            if not isinstance(models, list) or not models or any(not isinstance(m, dict) or
                    not isinstance(m.get("id"), str) or not m["id"].strip() for m in models):
                raise ValueError("configure at least one model per provider")
            if len({m["id"] for m in models}) != len(models):
                raise ValueError("duplicate model id")
            if "requestBodyExtras" in provider:
                extras = provider["requestBodyExtras"]
                reserved = {"model", "messages", "tools", "tool_choice", "functions", "function_call", "stream",
                            "stream_options", "input", "instructions", "response_format", "parallel_tool_calls",
                            "n", "max_tokens", "max_completion_tokens", "__proto__", "constructor", "prototype"}
                if provider.get("api") != "openai-completions" or not isinstance(extras, dict) or reserved.intersection(extras):
                    raise ValueError("invalid requestBodyExtras")
        self.plan(check_available=False)

    @property
    def providers(self):
        if "providers" in self.cfg:
            return self.cfg["providers"]
        return {"internal": self.cfg["provider"]}

    def credential(self, profile):
        return "synthetic" if self.demo else os.environ.get(credential_name(profile))

    def choices(self):
        return [dict(id=name, name=profile.get("displayName") or name, available=bool(self.credential(profile)),
                     models=[dict(id=m["id"], name=m.get("name") or m["id"]) for m in profile["models"]])
                for name, profile in self.providers.items()]

    def level_choices(self):
        return [dict(info, budget=self.levels[name]) for name, info in self.level_info.items()]

    def budget(self, level, overrides=None):
        if level not in self.levels:
            raise ValueError("未知调查等级")
        return configured_budget(self.levels[level], {} if overrides is None else overrides)

    def runtime_options(self):
        cfg = self.cfg
        skill = cfg.get("skillResources", {})
        validation = cfg.get("validationFeedback", {})
        reminder = cfg.get("repeatToolReminder", {})
        compaction = {"auto": False, "headroomTokens": 4096, "thresholdRatio": .8,
                      "retainRatio": .16, **cfg.get("compaction", {})}
        # retainTokens and retainRatio are alternative native knobs.
        if "retainTokens" in cfg.get("compaction", {}) and "retainRatio" not in cfg.get("compaction", {}):
            compaction.pop("retainRatio")
        prune_config = cfg.get("pruner") or {}
        # Preserve the old implicit head/tail budgets when an explicitly
        # smaller threshold is carried over from an earlier configuration.
        threshold = positive(prune_config.get("thresholdChars",32768),"pruner.thresholdChars")
        legacy_size = threshold < 32768
        pruner = {"enabled": False, "thresholdChars": threshold,
                  "headChars": 4096 if legacy_size else 16384,
                  "tailChars": 1024 if legacy_size else 8192, **prune_config}
        repeat = {"enabled": True, "thresholds": [3, 5, 8], "argumentsPreviewChars": 2000, **reminder}
        for name, value in (("compaction.auto", compaction["auto"]), ("pruner.enabled", pruner["enabled"]),
                            ("repeatToolReminder.enabled", repeat["enabled"])):
            if type(value) is not bool:
                raise ValueError(f"invalid {name}")
        for name in ("headChars","tailChars"):
            if type(pruner[name]) is not int or pruner[name] < 0:
                raise ValueError(f"invalid pruner.{name}")
        thresholds = repeat["thresholds"]
        if (not isinstance(thresholds,list) or not thresholds or
                any(type(t) is not int or t < 2 for t in thresholds) or len(set(thresholds)) != len(thresholds)):
            raise ValueError("invalid repeatToolReminder.thresholds")
        positive(repeat["argumentsPreviewChars"],"repeatToolReminder.argumentsPreviewChars")
        catalog_length = positive(cfg.get("skillCatalogDescriptionMaxLength", 1000),"skillCatalogDescriptionMaxLength")
        if catalog_length < 3:
            raise ValueError("invalid skillCatalogDescriptionMaxLength")
        return dict(
            compaction=compaction, pruner=pruner, repeatToolReminder=repeat,
            maxParallelToolCalls=positive(cfg.get("maxParallelToolCalls", 20), "maxParallelToolCalls"),
            skillCatalogDescriptionMaxLength=catalog_length,
            skillResources=dict(
                maxFileBytes=positive(skill.get("maxFileBytes"), "skillResources.maxFileBytes", unlimited=True),
                pageChars=positive(skill.get("pageChars", 32000), "skillResources.pageChars", unlimited=True)),
            validationFeedback=dict(
                maxIssues=positive(validation.get("maxIssues", DEFAULT_VALIDATION_FEEDBACK["maxIssues"]), "validationFeedback.maxIssues", unlimited=True),
                maxFeedbackChars=positive(validation.get("maxFeedbackChars", DEFAULT_VALIDATION_FEEDBACK["maxFeedbackChars"]), "validationFeedback.maxFeedbackChars", unlimited=True)))

    def category_catalog(self):
        if "categoryCatalog" not in self.cfg:
            return None
        data = read(self.base / self.cfg["categoryCatalog"])
        categories = data.get("categories") if isinstance(data, dict) else None
        if not isinstance(categories, list) or not categories:
            raise ValueError("invalid category catalog")
        ids = set()
        for category in categories:
            if (not isinstance(category, dict) or set(category) - {"id", "name", "description"}
                    or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", str(category.get("id", "")))
                    or not isinstance(category.get("id"), str) or category["id"] in ids
                    or not isinstance(category.get("name"), str) or not category["name"].strip()
                    or not isinstance(category.get("description", ""), str)):
                raise ValueError("invalid category entry")
            ids.add(category["id"])
        return dict(version=fingerprint(categories), categories=categories)

    def plan(self, provider=None, model=None, *, check_available=True, include_catalog=True):
        if provider is None and model is None:
            choice = self.cfg["defaultModel"] if "providers" in self.cfg else dict(provider="internal", model=self.cfg["model"])
            provider, model = choice["provider"], choice["model"]
        profile = self.providers.get(provider)
        if profile is None or not any(m["id"] == model for m in profile["models"]):
            raise ModelUnavailable("未配置所选模型来源或模型")
        if check_available and not self.credential(profile):
            raise ModelUnavailable("所选模型来源缺少服务端凭据")
        if self.demo and provider == "internal" and model == "demo":
            # The built-in fixture binds a new loopback port on each startup.
            endpoint = re.sub(r"^http://127\.0\.0\.1:\d+/v1$", "http://127.0.0.1/v1", profile["baseURL"])
            revision = "demo:" + connection_revision(dict(profile, baseURL=endpoint), model)
        else:
            revision = connection_revision(profile, model)
        return dict(provider=provider, model=model, revision=revision,
                    catalog=self.category_catalog() if include_catalog else None)

    def connection(self, selection):
        current = self.plan(selection["provider"], selection["model"], include_catalog=False)
        # Pre-migration demo selections stored an untagged hash including the lost port.
        legacy_demo = current["revision"].startswith("demo:") and re.fullmatch(r"[0-9a-f]{64}", selection["revision"])
        if not legacy_demo and current["revision"] != selection["revision"]:
            raise ModelUnavailable("该批次的模型连接配置已变更，请恢复原配置后重试")
        # Normalize runtime defaults after verifying the stored revision, so
        # adding a framework default does not invalidate legacy selections.
        profile = deepcopy(self.providers[selection["provider"]])
        profile.setdefault("streamIdleTimeoutMs", 600000)
        env = dict(self.env)
        env[credential_name(profile)] = self.credential(profile)
        return profile, env

    def profile(self, level, snapshot, run, selection, provider):
        if level not in self.levels:
            raise ValueError("调查等级配置已移除")
        cfg = deepcopy(self.cfg)
        extra = {**cfg.get(level, {}), **cfg.get("levels", {}).get(level, {})}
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
            server.setdefault("toolCallTimeoutMs", 180000)
            server.setdefault("maxInstructionBytes", 65536)
            server.setdefault("catalogDescriptionMaxLength", 512)
            if server["transport"] == "stdio":
                if server["command"] == "@python":
                    server["command"] = sys.executable
                    server["args"][0] = str((self.base/server["args"][0]).resolve())
                server.setdefault("env",{}).update(DIAGNOSE_SNAPSHOT=snapshot,DIAGNOSE_RUN=run)
            elif server["transport"] == "streamable-http":
                server.setdefault("headers",{}).update({"X-Diagnose-Snapshot":snapshot,"X-Diagnose-Run":run})
            else:
                raise ValueError("unknown transport")
        schema = read(ROOT/"diagnosis/schemas/report-v4.json")
        declarations = cfg.get("investigationDeclarations", "observe")
        prompt = (ROOT/"diagnosis/prompts/task.md").read_text("utf8")
        if declarations != "off":
            prompt += "\n"+(ROOT/"diagnosis/prompts/declaration.md").read_text("utf8")
        if selection["catalog"]:
            prompt += "\n本批次错误类别目录 " + json.dumps(selection["catalog"]["categories"], ensure_ascii=False)
        budget = selection.get("budget") or self.budget(level)
        steps = budget["steps"]
        prompt += "\n本轮预算 "+("不限制调查步数。" if steps is None else str(steps)+" 步。")+"来源性质 "+json.dumps(
            {name:src["kind"] for name,src in sources.items()})
        for p in paths("prompts"):
            prompt += "\n"+Path(p).read_text("utf8")
        return dict(**self.runtime_options(), steps=steps, skills=paths("skills"),servers=servers,
                    sources=sources,model=selection["model"],providerId=selection["provider"],provider=provider,
                    catalog=selection["catalog"],snapshot=snapshot,reportSchema=schema,prompt=prompt,declarations=declarations,
                    python=sys.executable,root=str(ROOT))
