from collections.abc import Callable
from queue import Empty, Queue
from threading import Lock, Thread
from typing import Generic, Self, TypeVar

from backend.common.base_domains import BaseDomain
from backend.common.models import BaseModel as DBBaseModel

ModelT = TypeVar("ModelT", bound=DBBaseModel)
ProcArgT = TypeVar("ProcArgT", bound=BaseDomain)
ProcRetT = TypeVar("ProcRetT", bound=BaseDomain)

_THREAD_TIMEOUT_SECONDS_IF_QUEUE_EMPTY = 60


class GenericPersistenceWorker(Generic[ModelT, ProcArgT, ProcRetT]):
    db_model_type: type[ModelT]
    worker_id: str
    process_func: Callable[[ProcArgT], ProcRetT]
    shutdown_callback: Callable[[str], None]
    queue: Queue = Queue()
    lock: Lock = Lock()
    thread: Thread | None = None

    @classmethod
    def create_worker(
        cls,
        db_model_type: type[ModelT],
        worker_id: str,
        process_func: Callable[[ProcArgT], ProcRetT],
        shutdown_callback: Callable[[str], None],
    ) -> Self:
        worker = cls(
            db_model_type=db_model_type,
            worker_id=worker_id,
            process_func=process_func,
            shutdown_callback=shutdown_callback,
        )
        worker.thread = Thread(target=worker._worker)
        worker.thread.start()
        return worker

    def __init__(
        self,
        db_model_type: type[ModelT],
        worker_id: str,
        process_func: Callable[[ProcArgT], ProcRetT],
        shutdown_callback: Callable[[str], None],
    ):
        self.db_model_type = db_model_type
        self.worker_id = worker_id
        self.process_func = process_func
        self.shutdown_callback = shutdown_callback

    def _worker(self) -> None:
        while True:
            try:
                item = self.queue.get(timeout=_THREAD_TIMEOUT_SECONDS_IF_QUEUE_EMPTY)
                if item is None:
                    break
                self.process_func(item)
            except Empty:
                with self.lock:
                    if self.queue.empty():
                        self.cleanup()
                        break

    def cleanup(self) -> None:
        print(
            f"Worker {self.worker_id} for {self.db_model_type.__name__} has shut down."
        )
        self.shutdown_callback(self.worker_id)

    def enqueue(self, item: ProcArgT) -> None:
        self.queue.put(item)

    def stop(self) -> None:
        self.queue.put(None)
        if self.thread:
            self.thread.join()


class GenericWorkerManager(Generic[ModelT, ProcArgT, ProcRetT]):
    workers: dict[str, GenericPersistenceWorker[ModelT, ProcArgT, ProcRetT]] = {}
    lock: Lock = Lock()
    _instances: dict[type[ModelT], Self] = {}

    @classmethod
    def get_instance(cls, db_model_type: type[ModelT]) -> Self:
        if db_model_type not in cls._instances:
            instance = cls()
            cls._instances[db_model_type] = instance
        return cls._instances[db_model_type]

    def get_worker(
        self,
        db_model_type: type[ModelT],
        worker_id: str,
        process_func: Callable[[ProcArgT], ProcArgT],
    ) -> GenericPersistenceWorker[ModelT, ProcArgT, ProcRetT]:
        with self.lock:
            if worker_id not in self.workers:
                worker = GenericPersistenceWorker.create_worker(
                    db_model_type=db_model_type,
                    worker_id=worker_id,
                    process_func=process_func,
                    shutdown_callback=self.on_worker_shutdown,
                )
                self.workers[worker_id] = worker
            return self.workers[worker_id]

    def on_worker_shutdown(self, worker_id: str) -> None:
        with self.lock:
            if worker_id in self.workers:
                del self.workers[worker_id]

    def stop_worker(self, worker_id: str) -> None:
        with self.lock:
            if worker_id in self.workers:
                self.workers[worker_id].stop()
                del self.workers[worker_id]

    def stop_all(self) -> None:
        with self.lock:
            for worker_id in list(self.workers.keys()):
                self.stop_worker(worker_id)
