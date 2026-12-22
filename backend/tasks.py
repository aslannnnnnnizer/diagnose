import json
import threading
import sqlite3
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

    def save(self, job, result):
        while True:
            try:
                self.store.save(job,result)
                return
            except sqlite3.OperationalError as exc:
                if "locked" not in str(exc):
                    raise
                if self.shutdown.wait(.4):
                    # Restart recovery will reconcile a remaining running row.
                    return

    def loop(self):
        while not self.shutdown.is_set():
            try:
                job = self.store.claim(self.legacy_selection,
                    lambda level: self.settings.budget(level) if level in self.settings.levels else None)
            except sqlite3.OperationalError as exc:
                # A large import can briefly hold the SQLite write lock.
                if "locked" not in str(exc):
                    raise
                self.shutdown.wait(.4)
                continue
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
                             cancelled,lambda result:self.save(job,result), json.loads(job["selection"]))
            except Exception:
                result = {"status":"worker_error"}
            self.save(job,result)
