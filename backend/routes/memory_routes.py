from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from services.memory_service import (
    create_memory,
    get_all_memories,
    get_memory_by_id,
    update_memory,
    delete_memory,
    get_all_categories,
    search_memories
)

from services.memory_service import (
    create_memory,
    get_all_memories,
    get_memory_by_id,
    update_memory,
    delete_memory,
    get_all_categories
)

router = APIRouter(prefix="/api/memory", tags=["Memory"])


class MemoryCreate(BaseModel):
    title: str
    content: str
    category_id: Optional[int] = None
    source: Optional[str] = "manual"


class MemoryUpdate(BaseModel):
    title: str
    content: str
    category_id: Optional[int] = None


@router.get("/categories")
def list_categories():
    return {
        "success": True,
        "categories": get_all_categories()
    }


@router.post("/")
def add_memory(memory: MemoryCreate):
    new_memory = create_memory(
        title=memory.title,
        content=memory.content,
        category_id=memory.category_id,
        source=memory.source
    )

    return {
        "success": True,
        "memory": new_memory
    }


@router.get("/")
def list_memories():
    return {
        "success": True,
        "memories": get_all_memories()
    }

@router.get("/search")
def search_memory(q: str):
    results = search_memories(q)

    return {
        "success": True,
        "query": q,
        "count": len(results),
        "memories": results
    }

@router.get("/{memory_id}")
def read_memory(memory_id: int):
    memory = get_memory_by_id(memory_id)

    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")

    return {
        "success": True,
        "memory": memory
    }


@router.put("/{memory_id}")
def edit_memory(memory_id: int, memory: MemoryUpdate):
    existing = get_memory_by_id(memory_id)

    if not existing:
        raise HTTPException(status_code=404, detail="Memory not found")

    updated = update_memory(
        memory_id=memory_id,
        title=memory.title,
        content=memory.content,
        category_id=memory.category_id
    )

    return {
        "success": True,
        "memory": updated
    }


@router.delete("/{memory_id}")
def remove_memory(memory_id: int):
    deleted = delete_memory(memory_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Memory not found")

    return {
        "success": True,
        "message": "Memory deleted successfully"
    }

