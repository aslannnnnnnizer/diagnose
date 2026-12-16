import json
import threading
from uuid import uuid4
from .worker import run


class Scheduler:
    def __init__(self, store, settings):
        self.store, self.settings = store, settings
        self.legacy_selection = settings.plan(check_available=False)
        self.shutdown = threading.Event()
        self.threads = [threading.Thread(target=self.loop,daemon=True) for _ in range(settings.concurrency)]

    def start(self):
        for thread in self.threads:
            thread.start()

    def close(self):
        self.shutdown.set()
        for thread in self.threads:
            thread.join()

    def loop(self):
        while not self.shutdown.is_set():
            job = self.store.claim(self.legacy_selection)
            if job is None:
                self.shutdown.wait(.4)
                continue

            def cancelled():
                if self.shutdown.is_set():
                    return "interrupted"
                if self.store.stopped(job["batch"]):
                    return "cancelled"

            try:
                work = self.store.db.parent/"runs"/uuid4().hex
                result = run(self.settings,work,json.loads(job["raw"]),job["level"],
                             cancelled,lambda result:self.store.save(job,result), json.loads(job["selection"]))
            except Exception:
                result = {"status":"worker_error"}
            self.store.save(job,result)
