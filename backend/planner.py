import os
import json
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def plan_task(user_goal: str):
    """
    Use LLM to convert user goal into executable task list.
    """

    prompt = f"""
You are a planner for a personal knowledge agent.

Your job is to break the user's request into executable tasks.

Available tools:

1. search
- Use this when the user asks about uploaded documents, files, notes, or knowledge base.

2. memory
- Use this when the user asks about previous conversations, past context, or memory.

3. chat
- Use this to generate the final answer.

User request:
{user_goal}

Return JSON only. Do not include markdown. Do not explain.

Required format:

{{
  "tasks": [
    {{
      "id": 1,
      "tool": "search",
      "task": "Search relevant documents",
      "query": "..."
    }},
    {{
      "id": 2,
      "tool": "memory",
      "task": "Search memory",
      "query": "..."
    }},
    {{
      "id": 3,
      "tool": "chat",
      "task": "Generate final answer",
      "query": "..."
    }}
  ]
}}

Rules:
- Always include a final chat task.
- For any factual question, concept explanation, technical question, definition question, or "what is..." question, include search first.
- If the user asks about uploaded documents, files, notes, knowledge base, or any stored information, include search.
- If the user asks about previous conversations, past context, history, or memory, include memory.
- If the request is casual conversation, greeting, writing, rewriting, or opinion-based, only include chat.
- Only use these tools: search, memory, chat.
"""

    response = client.responses.create(
        model="gpt-4.1-mini",
        input=prompt,
    )

    text = response.output_text

    try:
        plan = json.loads(text)
        return plan

    except json.JSONDecodeError:
        return {
            "tasks": [
                {
                    "id": 1,
                    "tool": "chat",
                    "task": "Generate final answer",
                    "query": user_goal
                }
            ]
        }


def mock_plan():
    return {
        "tasks": [
            {
                "id": 1,
                "tool": "search",
                "task": "Search relevant documents",
                "query": "Search knowledge base"
            },
            {
                "id": 2,
                "tool": "memory",
                "task": "Search memory",
                "query": "Search memory"
            },
            {
                "id": 3,
                "tool": "chat",
                "task": "Generate final answer",
                "query": "Generate final answer"
            }
        ]
    }