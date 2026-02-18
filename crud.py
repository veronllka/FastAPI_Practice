from databases import Database
from sqlalchemy import insert, select, update, delete
from datetime import datetime
import models
import schemas


class TaskRepository:
    def __init__(self, database: Database):
        self.database = database

    async def _categories_for_task_ids(self, task_ids: list[int]) -> dict[int, list[dict]]:
        if not task_ids:
            return {}

        q = (
            select(
                models.task_categories.c.task_id,
                models.categories.c.id,
                models.categories.c.name
            )
            .select_from(
                models.task_categories.join(
                    models.categories,
                    models.categories.c.id == models.task_categories.c.category_id
                )
            )
            .where(models.task_categories.c.task_id.in_(task_ids))
        )

        rows = await self.database.fetch_all(q)
        mapping: dict[int, list[dict]] = {tid: [] for tid in task_ids}
        for r in rows:
            mapping[int(r["task_id"])].append({"id": int(r["id"]), "name": r["name"]})
        return mapping

    async def get_all(self, completed: bool | None = None, skip: int = 0, limit: int = 10) -> list[dict]:
        q = select(models.tasks)

        #  фильтрация 
        if completed is not None:
            q = q.where(models.tasks.c.is_completed == completed)

        #  пагинация
        q = q.offset(skip).limit(limit)

        rows = await self.database.fetch_all(q)
        tasks_list = [dict(r) for r in rows]

        ids = [t["id"] for t in tasks_list]
        cats_map = await self._categories_for_task_ids(ids)

        for t in tasks_list:
            t["categories"] = cats_map.get(t["id"], [])
        return tasks_list

    async def get_by_id(self, task_id: int) -> dict | None:
        q = select(models.tasks).where(models.tasks.c.id == task_id)
        row = await self.database.fetch_one(q)
        if not row:
            return None

        task = dict(row)
        cats_map = await self._categories_for_task_ids([task_id])
        task["categories"] = cats_map.get(task_id, [])
        return task

    async def create(self, task: schemas.TaskCreate) -> int:
        q = insert(models.tasks).values(
            title=task.title,
            description=task.description,
            is_completed=False,
            created_at=datetime.utcnow()
        )
        task_id = await self.database.execute(q)
        return int(task_id)

    async def update(self, task_id: int, task: schemas.TaskUpdate) -> bool:
        exists = await self.get_by_id(task_id)
        if not exists:
            return False

        values = task.model_dump(exclude_unset=True)
        values = {k: v for k, v in values.items() if v is not None}
        if not values:
            return True

        q = update(models.tasks).where(models.tasks.c.id == task_id).values(**values)
        await self.database.execute(q)
        return True

    async def delete(self, task_id: int) -> bool:
        exists = await self.get_by_id(task_id)
        if not exists:
            return False

        # удалить связи
        await self.database.execute(
            delete(models.task_categories).where(models.task_categories.c.task_id == task_id)
        )
        # удалить задачу
        await self.database.execute(
            delete(models.tasks).where(models.tasks.c.id == task_id)
        )
        return True

    async def add_category(self, task_id: int, category_id: int) -> bool:
        t = await self.database.fetch_one(select(models.tasks.c.id).where(models.tasks.c.id == task_id))
        if not t:
            return False

        c = await self.database.fetch_one(select(models.categories.c.id).where(models.categories.c.id == category_id))
        if not c:
            return False

        exists = await self.database.fetch_one(
            select(models.task_categories)
            .where(models.task_categories.c.task_id == task_id)
            .where(models.task_categories.c.category_id == category_id)
        )
        if exists:
            return True

        await self.database.execute(
            insert(models.task_categories).values(task_id=task_id, category_id=category_id)
        )
        return True

    async def remove_category(self, task_id: int, category_id: int) -> bool:
        await self.database.execute(
            delete(models.task_categories)
            .where(models.task_categories.c.task_id == task_id)
            .where(models.task_categories.c.category_id == category_id)
        )
        return True


class CategoryRepository:
    def __init__(self, database: Database):
        self.database = database

    async def get_all(self) -> list[dict]:
        rows = await self.database.fetch_all(select(models.categories))
        return [dict(r) for r in rows]

    async def get_by_id(self, category_id: int) -> dict | None:
        row = await self.database.fetch_one(
            select(models.categories).where(models.categories.c.id == category_id)
        )
        return dict(row) if row else None

    async def create(self, category: schemas.CategoryCreate) -> int:
        category_id = await self.database.execute(
            insert(models.categories).values(name=category.name)
        )
        return int(category_id)

    async def update(self, category_id: int, category: schemas.CategoryUpdate) -> bool:
        exists = await self.get_by_id(category_id)
        if not exists:
            return False

        values = category.model_dump(exclude_unset=True)
        values = {k: v for k, v in values.items() if v is not None}
        if not values:
            return True

        await self.database.execute(
            update(models.categories).where(models.categories.c.id == category_id).values(**values)
        )
        return True

    async def delete(self, category_id: int) -> bool:
        exists = await self.get_by_id(category_id)
        if not exists:
            return False

        # удалить связи
        await self.database.execute(
            delete(models.task_categories).where(models.task_categories.c.category_id == category_id)
        )
        # удалить категорию
        await self.database.execute(
            delete(models.categories).where(models.categories.c.id == category_id)
        )
        return True
