import json
import os
from contextlib import asynccontextmanager
from typing import Literal
from fastapi import FastAPI, HTTPException, Request, Response, Query
from fastapi.staticfiles import StaticFiles
from fastapi.concurrency import run_in_threadpool
from .settings import ModelUnavailable, Settings, ROOT, DATA
from .sample import parse
from .storage import Store
from .tasks import Scheduler


def create(data=DATA,config=None):
    settings = Settings(config)
    store = Store(data)

    @asynccontextmanager
    async def lifespan(app):
        if settings.demo:
            from examples.model import start
            model = start()
            settings.cfg["provider"]["baseURL"] = f"http://127.0.0.1:{model.server_port}/v1"
        scheduler = Scheduler(store,settings)
        scheduler.start()
        try:
            yield
        finally:
            scheduler.close()
            if settings.demo:
                model.shutdown()
                model.server_close()

    app = FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)

    @app.middleware("http")
    async def protect(request: Request,call_next):
        if request.method=="POST" and request.headers.get("x-diagnose")!="1":
            return Response(status_code=403)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = ("default-src 'self'; object-src 'none'; "
            "frame-ancestors 'none'; base-uri 'none'; frame-src "+(settings.viewer or "'none'"))
        return response

    @app.get("/api/config")
    def info():
        samples = ROOT/"examples/samples.jsonl"
        default = settings.plan(check_available=False, include_catalog=False)
        return dict(synthetic=settings.demo,viewer=settings.viewer,displayName=settings.display_name,
                    providers=settings.choices(),defaultModel={k:default[k] for k in ("provider","model")},
                    samples=[json.loads(s) for s in samples.read_text("utf8").splitlines()] if settings.demo else [])

    @app.get("/api/batches")
    def batches():
        return store.batches()

    @app.post("/api/batches",status_code=201)
    async def upload(request: Request,level: Literal["basic","deep"]="basic",
                     name: str=Query("未命名批次",max_length=255), file: str=Query("samples.jsonl",max_length=255),
                     provider: str | None=Query(None,max_length=64), model: str | None=Query(None,max_length=512)):
        try:
            selection = settings.plan(provider, model)
        except ModelUnavailable as exc:
            raise HTTPException(422, str(exc)) from exc
        except (OSError, ValueError) as exc:
            raise HTTPException(503, "根因类别目录不可用") from exc
        raw = bytearray()
        async for chunk in request.stream():
            raw.extend(chunk)
            if len(raw)>10*1024*1024:
                raise HTTPException(413,"文件超过 10 MiB")
        try:
            rows = await run_in_threadpool(parse,raw)
        except ValueError:
            raise HTTPException(422,"请上传 1 到 500 行 UTF-8 JSONL")
        return {"id":await run_in_threadpool(store.create,name,file,level,rows,selection)}

    @app.get("/api/batches/{bid}")
    def detail(bid:str):
        try:
            return store.batches(bid)
        except KeyError:
            raise HTTPException(404,"批次不存在")

    @app.post("/api/batches/{bid}/{action}")
    def change(bid:str,action:Literal["stop","retry"]):
        try:
            store.change(bid,action)
        except KeyError:
            raise HTTPException(404,"批次不存在")
        except ValueError:
            raise HTTPException(409,"请等待当前任务结束")
        return detail(bid)

    @app.get("/api/batches/{bid}/export")
    def export(bid:str):
        batch = detail(bid)
        lines = []
        for item in batch["items"]:
            row = dict(item, batch=bid, level=batch["level"])
            result = item["result"] or {}
            if "provider" in result and "model" in result:
                row.update(provider=result["provider"], model=result["model"])
            lines.append(json.dumps(row, ensure_ascii=False) + "\n")
        return Response("".join(lines), media_type="application/x-ndjson",
                        headers={"Content-Disposition":'attachment; filename="diagnose-results.jsonl"'})

    app.mount("/",StaticFiles(directory=ROOT/"web",html=True))
    return app


if __name__=="__main__":
    import uvicorn
    uvicorn.run(create(config=os.getenv("DIAGNOSE_CONFIG")),host=os.getenv("DIAGNOSE_HOST","127.0.0.1"),
                port=int(os.getenv("DIAGNOSE_PORT","4327")))
