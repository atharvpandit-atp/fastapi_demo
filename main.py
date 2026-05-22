from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

app = FastAPI(title="Day 1 FastAPI Demo")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, specify your exact frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory database (Resets when server restarts)
tasks_db = {
    1: {"id": 1, "title": "Learn HTTP Methods", "completed": True, "notes": "Read Day 1 docs"},
    2: {"id": 2, "title": "Setup FastAPI on Ubuntu", "completed": False, "notes": "Pending installation"}
}

# Pydantic Schemas for Data Validation (Backend Trust Boundary)
class TaskCreate(BaseModel):
    title: str
    completed: bool = False
    notes: Optional[str] = None

class TaskUpdate(BaseModel): # For PUT (Full Update)
    title: str
    completed: bool
    notes: Optional[str] = None

class TaskPatch(BaseModel): # For PATCH (Partial Update)
    title: Optional[str] = None
    completed: Optional[bool] = None
    notes: Optional[str] = None

# --- HTTP METHODS ---

# 1. GET (Read all or read one)
@app.get("/tasks")
def get_all_tasks():
    return list(tasks_db.values())

@app.get("/tasks/{task_id}")
def get_task(task_id: int):
    if task_id not in tasks_db:
        raise HTTPException(status_code=404, detail="Task not found")
    return tasks_db[task_id]

# 2. POST (Create new data)
@app.post("/tasks", status_code=status.HTTP_201_CREATED)
def create_task(task: TaskCreate):
    new_id = max(tasks_db.keys()) + 1 if tasks_db else 1
    new_task = {"id": new_id, **task.model_dump()}
    tasks_db[new_id] = new_task
    return new_task

# 3. PUT (Replace/Overwrite existing data completely)
@app.put("/tasks/{task_id}")
def update_task_completely(task_id: int, task_data: TaskUpdate):
    if task_id not in tasks_db:
        raise HTTPException(status_code=404, detail="Task not found")
    
    updated_task = {"id": task_id, **task_data.model_dump()}
    tasks_db[task_id] = updated_task
    return updated_task

# 4. PATCH (Modify specific fields partially)
@app.patch("/tasks/{task_id}")
def update_task_partially(task_id: int, task_data: TaskPatch):
    if task_id not in tasks_db:
        raise HTTPException(status_code=404, detail="Task not found")
    
    stored_task = tasks_db[task_id]
    # Filter out fields that weren't sent in the request
    update_fields = task_data.model_dump(exclude_unset=True)
    
    for key, value in update_fields.items():
        stored_task[key] = value
        
    tasks_db[task_id] = stored_task
    return stored_task

# 5. DELETE (Remove data)
@app.delete("/tasks/{task_id}")
def delete_task(task_id: int):
    if task_id not in tasks_db:
        raise HTTPException(status_code=404, detail="Task not found")
    del tasks_db[task_id]
    return {"detail": f"Task {task_id} successfully deleted"}
