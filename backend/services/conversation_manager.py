from database import SessionLocal, ChatMessage


def get_recent_conversation(session_id: str, limit: int = 6):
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

        return [
            {
                "user_message": msg.user_message,
                "ai_response": msg.ai_response,
                "created_at": msg.created_at
            }
            for msg in messages
        ]

    finally:
        db.close()


def build_conversation_context(messages):
    if not messages:
        return "No previous conversation in this session."

    context = ""

    for msg in messages:
        context += f"""
User:
{msg["user_message"]}

Assistant:
{msg["ai_response"]}

---
"""

    return context