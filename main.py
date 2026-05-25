from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional
from contextlib import asynccontextmanager
from datetime import datetime, timezone
import itertools


# --------------------------------------------------------------------------- #
#  Lifespan: runs startup/shutdown logic cleanly (replaces deprecated events)  #
# --------------------------------------------------------------------------- #
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("🚀 FastAPI Task API started")
    yield
    # Shutdown
    print("🛑 FastAPI Task API shutting down")


app = FastAPI(
    title="Task API",
    description="A clean REST API for managing tasks",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # Lock down to your frontend domain in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------------------------------- #
#  In-memory store + auto-incrementing ID counter                              #
# --------------------------------------------------------------------------- #
_id_counter = itertools.count(start=3)   # next free ID starts at 3

tasks_db: dict[int, dict] = {
    1: {
        "id": 1,
        "title": "Learn HTTP Methods",
        "completed": True,
        "notes": "Read Day 1 docs",
        "created_at": "2025-01-01T09:00:00Z",
    },
    2: {
        "id": 2,
        "title": "Setup FastAPI on Ubuntu",
        "completed": False,
        "notes": "Pending installation",
        "created_at": "2025-01-01T10:00:00Z",
    },
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


# --------------------------------------------------------------------------- #
#  Pydantic schemas                                                             #
# --------------------------------------------------------------------------- #
class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    completed: bool = False
    notes: Optional[str] = Field(default=None, max_length=1000)


class TaskUpdate(BaseModel):          # PUT — full replacement
    title: str = Field(..., min_length=1, max_length=200)
    completed: bool
    notes: Optional[str] = Field(default=None, max_length=1000)


class TaskPatch(BaseModel):           # PATCH — partial update
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    completed: Optional[bool] = None
    notes: Optional[str] = Field(default=None, max_length=1000)


# --------------------------------------------------------------------------- #
#  Helper                                                                       #
# --------------------------------------------------------------------------- #
def _get_task_or_404(task_id: int) -> dict:
    if task_id not in tasks_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found.",
        )
    return tasks_db[task_id]


# --------------------------------------------------------------------------- #
#  Routes                                                                       #
# --------------------------------------------------------------------------- #

@app.get("/health", tags=["meta"])
def health_check():
    """Quick liveness probe."""
    return {"status": "ok", "timestamp": _now_iso()}


# GET — list all tasks
@app.get("/tasks", tags=["tasks"])
def get_all_tasks():
    return list(tasks_db.values())


# GET — single task
@app.get("/tasks/{task_id}", tags=["tasks"])
def get_task(task_id: int):
    return _get_task_or_404(task_id)


# POST — create
@app.post("/tasks", status_code=status.HTTP_201_CREATED, tags=["tasks"])
def create_task(task: TaskCreate):
    new_id = next(_id_counter)
    new_task = {"id": new_id, **task.model_dump(), "created_at": _now_iso()}
    tasks_db[new_id] = new_task
    return new_task


# PUT — full replacement
@app.put("/tasks/{task_id}", tags=["tasks"])
def replace_task(task_id: int, task_data: TaskUpdate):
    existing = _get_task_or_404(task_id)
    updated = {
        "id": task_id,
        **task_data.model_dump(),
        "created_at": existing.get("created_at", _now_iso()),
    }
    tasks_db[task_id] = updated
    return updated


# PATCH — partial update
@app.patch("/tasks/{task_id}", tags=["tasks"])
def patch_task(task_id: int, task_data: TaskPatch):
    stored = _get_task_or_404(task_id)
    changes = task_data.model_dump(exclude_unset=True)
    stored.update(changes)
    tasks_db[task_id] = stored
    return stored


# DELETE — remove
@app.delete("/tasks/{task_id}", status_code=status.HTTP_200_OK, tags=["tasks"])
def delete_task(task_id: int):
    _get_task_or_404(task_id)
    del tasks_db[task_id]
    return {"detail": f"Task {task_id} deleted successfully."}
