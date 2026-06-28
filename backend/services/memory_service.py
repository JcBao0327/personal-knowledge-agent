from database import get_db

def create_memory(title, content, category_id=None, source="manual"):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO memories (title, content, category_id, source)
    VALUES (?, ?, ?, ?)
    """, (title, content, category_id, source))

    conn.commit()
    memory_id = cursor.lastrowid
    conn.close()

    return get_memory_by_id(memory_id)


def get_all_memories():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT 
        memories.id,
        memories.title,
        memories.content,
        memories.source,
        memories.created_at,
        memories.updated_at,
        memory_categories.name AS category
    FROM memories
    LEFT JOIN memory_categories
    ON memories.category_id = memory_categories.id
    ORDER BY memories.created_at DESC
    """)

    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]


def get_memory_by_id(memory_id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT 
        memories.id,
        memories.title,
        memories.content,
        memories.source,
        memories.created_at,
        memories.updated_at,
        memory_categories.name AS category
    FROM memories
    LEFT JOIN memory_categories
    ON memories.category_id = memory_categories.id
    WHERE memories.id = ?
    """, (memory_id,))

    row = cursor.fetchone()
    conn.close()

    return dict(row) if row else None


def update_memory(memory_id, title, content, category_id=None):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    UPDATE memories
    SET title = ?, content = ?, category_id = ?, updated_at = CURRENT_TIMESTAMP
    WHERE id = ?
    """, (title, content, category_id, memory_id))

    conn.commit()
    conn.close()

    return get_memory_by_id(memory_id)


def delete_memory(memory_id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
    conn.commit()

    deleted = cursor.rowcount > 0
    conn.close()

    return deleted


def get_all_categories():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM memory_categories")
    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]

def search_memories(query: str):
    conn = get_db()
    cursor = conn.cursor()

    search_text = f"%{query}%"

    cursor.execute("""
        SELECT 
            memories.id,
            memories.title,
            memories.content,
            memories.source,
            memories.created_at,
            memories.updated_at,
            memory_categories.name AS category
        FROM memories
        LEFT JOIN memory_categories
        ON memories.category_id = memory_categories.id
        WHERE memories.title LIKE ?
        OR memories.content LIKE ?
        OR memory_categories.name LIKE ?
        ORDER BY memories.updated_at DESC
    """, (search_text, search_text, search_text))

    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]

def get_recent_summaries(limit: int = 3):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT 
            id,
            title,
            content,
            source,
            created_at,
            updated_at
        FROM memories
        WHERE source = 'conversation_summary'
        ORDER BY created_at DESC
        LIMIT ?
    """, (limit,))

    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]

def get_user_preferences():
    memories = get_all_memories()

    preferences = []

    for memory in memories:
        content = memory["content"]

        if (
            "likes" in content.lower()
            or "prefers" in content.lower()
            or "dislikes" in content.lower()
        ):
            preferences.append(content)

    return preferences