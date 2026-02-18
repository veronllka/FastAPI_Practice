from fastapi import APIRouter, HTTPException, Depends, status
from typing import List
import schemas
from crud import TaskRepository
from database import database

router = APIRouter(prefix="/tasks", tags=["tasks"])

async def get_repo():
    return TaskRepository(database)

@router.get("/", response_model=List[schemas.TaskResponse])
async def get_tasks(repo: TaskRepository = Depends(get_repo)):
    return await repo.get_all()

@router.get("/{task_id}", response_model=schemas.TaskResponse)
async def get_task(task_id: int, repo: TaskRepository = Depends(get_repo)):
    task = await repo.get_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@router.post("/", response_model=schemas.TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(task: schemas.TaskCreate, repo: TaskRepository = Depends(get_repo)):
    task_id = await repo.create(task)
    return await repo.get_by_id(task_id)

@router.put("/{task_id}", response_model=schemas.TaskResponse)
async def update_task(task_id: int, task: schemas.TaskUpdate, repo: TaskRepository = Depends(get_repo)):
    ok = await repo.update(task_id, task)
    if not ok:
        raise HTTPException(status_code=404, detail="Task not found")
    return await repo.get_by_id(task_id)

@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: int, repo: TaskRepository = Depends(get_repo)):
    ok = await repo.delete(task_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Task not found")
    return None
