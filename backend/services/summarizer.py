from database import SessionLocal, ChatMessage
from services.memory_service import create_memory


def get_conversation_count(session_id: str):
    db = SessionLocal()

    try:
        count = (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == session_id)
            .count()
        )
        return count

    finally:
        db.close()


def get_recent_messages_for_summary(session_id: str, limit: int = 20):
    db = SessionLocal()

    try:
        messages = (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.desc())
            .limit(limit)
            .all()
        )

        messages = list(reversed(messages))

        conversation_text = ""

        for msg in messages:
            conversation_text += f"""
User:
{msg.user_message}

Assistant:
{msg.ai_response}

---
"""

        return conversation_text

    finally:
        db.close()


def summarize_conversation(client, session_id: str):
    conversation_text = get_recent_messages_for_summary(
        session_id=session_id,
        limit=20
    )

    if not conversation_text.strip():
        return None

    prompt = f"""
Summarize the following conversation into a concise long-term memory summary.

Extract:
- key user goals
- user preferences
- important project context
- unresolved problems
- decisions already made

Conversation:
{conversation_text}

Return a clear summary in 5-8 bullet points.
"""

    response = client.responses.create(
        model="gpt-4.1-mini",
        input=[
            {
                "role": "system",
                "content": "You summarize conversations for a personal knowledge agent."
            },
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    summary_text = response.output_text

    saved_memory = create_memory(
        title=f"Conversation Summary - {session_id}",
        content=summary_text,
        category_id=4,
        source="conversation_summary"
    )

    return saved_memory