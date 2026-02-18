from fastapi import APIRouter, HTTPException, Depends, status
from typing import List
import schemas
from crud import CategoryRepository
from database import database

router = APIRouter(prefix="/categories", tags=["categories"])

async def get_repo():
    return CategoryRepository(database)

@router.get("/", response_model=List[schemas.CategoryResponse])
async def get_categories(repo: CategoryRepository = Depends(get_repo)):
    return await repo.get_all()

@router.get("/{category_id}", response_model=schemas.CategoryResponse)
async def get_category(category_id: int, repo: CategoryRepository = Depends(get_repo)):
    cat = await repo.get_by_id(category_id)
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    return cat

@router.post("/", response_model=schemas.CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(category: schemas.CategoryCreate, repo: CategoryRepository = Depends(get_repo)):
    category_id = await repo.create(category)
    return await repo.get_by_id(category_id)

@router.put("/{category_id}", response_model=schemas.CategoryResponse)
async def update_category(category_id: int, category: schemas.CategoryUpdate, repo: CategoryRepository = Depends(get_repo)):
    ok = await repo.update(category_id, category)
    if not ok:
        raise HTTPException(status_code=404, detail="Category not found")
    return await repo.get_by_id(category_id)

@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(category_id: int, repo: CategoryRepository = Depends(get_repo)):
    ok = await repo.delete(category_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Category not found")
    return None
