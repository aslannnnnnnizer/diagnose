import json
import os
from contextlib import asynccontextmanager
from io import TextIOWrapper
from tempfile import TemporaryFile
from typing import Literal
from fastapi import FastAPI, HTTPException, Request, Response, Query
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.concurrency import run_in_threadpool
from .settings import ModelUnavailable, Settings, ROOT, DATA
from .sample import parse_lines
from .storage import Store
from .tasks import Scheduler


def create(data=DATA,config=None):
    settings = Settings(config)
    store = Store(data, settings.busy_timeout)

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
                    levels=settings.level_choices(),defaultLevel=settings.default_level,maxUploadBytes=settings.max_upload_bytes,
                    workbench=dict(pageSize=settings.page_size,pollIntervalMs=settings.poll_interval),
                    samples=[json.loads(s) for s in samples.read_text("utf8").splitlines()] if settings.demo else [])

    @app.get("/api/batches")
    def batches(offset: int | None=Query(None,ge=0), limit: int | None=Query(None,ge=1)):
        if offset is not None or limit is not None:
            return store.batch_page(offset or 0,limit or settings.page_size)
        return store.batches()

    @app.post("/api/batches",status_code=201)
    async def upload(request: Request,level: str | None=Query(None,max_length=64),
                     name: str=Query("未命名批次",max_length=255), file: str=Query("samples.jsonl",max_length=255),
                     provider: str | None=Query(None,max_length=64), model: str | None=Query(None,max_length=512),
                     steps: str | None=None, seconds: str | None=None):
        level = settings.default_level if level is None else level
        try:
            if level not in settings.level_info:
                raise ValueError("invalid level")
            overrides = {key: None if value == "null" else int(value)
                         for key,value in (("steps", steps), ("seconds", seconds)) if value is not None}
            budget = settings.budget(level, overrides)
        except ValueError as exc:
            raise HTTPException(422,"调查等级或预算无效；预算须为正整数或 null") from exc
        try:
            selection = settings.plan(provider, model)
        except ModelUnavailable as exc:
            raise HTTPException(422, str(exc)) from exc
        except (OSError, ValueError) as exc:
            raise HTTPException(503, "根因类别目录不可用") from exc
        selection.update(budget=budget,levelLabel=settings.level_info[level]["label"])
        # The network transfer never holds a SQLite write transaction. Once
        # received, UTF-8 decoding and insertion stream from the temporary file.
        size = 0
        with TemporaryFile(mode="w+b") as raw:
            async for chunk in request.stream():
                size += len(chunk)
                if settings.max_upload_bytes is not None and size > settings.max_upload_bytes:
                    raise HTTPException(413,f"文件超过 {settings.max_upload_bytes} 字节")
                await run_in_threadpool(raw.write,chunk)

            def ingest():
                raw.seek(0)
                # Validate and normalize before taking the database write lock.
                with TemporaryFile(mode="w+t",encoding="utf8") as normalized:
                    with TextIOWrapper(raw,encoding="utf-8-sig") as source:
                        for row in parse_lines(source):
                            normalized.write(json.dumps(row,ensure_ascii=False)+"\n")
                    normalized.seek(0)
                    return store.create(name,file,level,(json.loads(line) for line in normalized),selection)
            try:
                bid = await run_in_threadpool(ingest)
            except ValueError as exc:
                raise HTTPException(422,"请上传非空 UTF-8 JSONL") from exc
        return {"id":bid}

    @app.get("/api/batches/{bid}")
    def detail(bid:str, summary: bool=False):
        try:
            return store.batches(bid, summary=summary)
        except KeyError:
            raise HTTPException(404,"批次不存在")

    @app.get("/api/batches/{bid}/samples")
    def samples(bid:str, offset:int=Query(0,ge=0), limit:int | None=Query(None,ge=1),
                query:str="", state:str="", anchor:int | None=Query(None,ge=1)):
        try:
            return store.sample_page(bid,offset,limit or settings.page_size,query,state,anchor)
        except KeyError as exc:
            raise HTTPException(404,"批次不存在") from exc
        except ValueError as exc:
            raise HTTPException(422,"样本状态筛选无效") from exc

    @app.get("/api/batches/{bid}/samples/{line}")
    def sample(bid:str,line:int):
        try:
            return store.sample(bid,line)
        except KeyError as exc:
            raise HTTPException(404,"样本不存在") from exc

    @app.post("/api/batches/{bid}/{action}")
    def change(bid:str,action:Literal["stop","retry"], summary:bool=False):
        try:
            store.change(bid,action)
        except KeyError:
            raise HTTPException(404,"批次不存在")
        except ValueError:
            raise HTTPException(409,"请等待当前任务结束")
        return detail(bid,summary)

    @app.get("/api/batches/{bid}/export")
    def export(bid:str):
        detail(bid,True)
        return StreamingResponse(store.export(bid), media_type="application/x-ndjson",
                        headers={"Content-Disposition":'attachment; filename="diagnose-results.jsonl"'})

    app.mount("/",StaticFiles(directory=ROOT/"web",html=True))
    return app


if __name__=="__main__":
    import uvicorn
    uvicorn.run(create(config=os.getenv("DIAGNOSE_CONFIG")),host=os.getenv("DIAGNOSE_HOST","127.0.0.1"),
                port=int(os.getenv("DIAGNOSE_PORT","4327")))
