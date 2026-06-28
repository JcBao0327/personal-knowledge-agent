import os
import json
from dotenv import load_dotenv
from openai import OpenAI

from planner import plan_task
from executor import execute_tasks

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def generate_final_answer(user_message: str, plan, tool_results):
    """
    Generate final answer based on tool results.
    """

    prompt = f"""
You are a personal knowledge assistant.

Answer the user's question using the tool results below.

User question:
{user_message}

Plan:
{json.dumps(plan, ensure_ascii=False, indent=2)}

Tool results:
{json.dumps(tool_results, ensure_ascii=False, indent=2)}

Rules:
- Use the search results if they are relevant.
- Use memory results if they are relevant.
- If there is not enough information, say you could not find enough relevant information.
- Answer clearly and naturally.
"""

    response = client.responses.create(
        model="gpt-4.1-mini",
        input=prompt,
    )

    return response.output_text


def run_agent(user_message: str):
    """
    Run planner -> executor -> final answer.
    """

    try:
        plan = plan_task(user_message)
    except Exception:
        plan = {
            "tasks": [
                {
                    "id": 1,
                    "tool": "chat",
                    "task": "Generate final answer",
                    "query": user_message
                }
            ]
        }

    tasks = plan.get("tasks", [])

    tool_results = execute_tasks(
        tasks=tasks,
        user_message=user_message
    )

    final_answer = generate_final_answer(
        user_message=user_message,
        plan=plan,
        tool_results=tool_results
    )

    return {
        "plan": plan,
        "tool_results": tool_results,
        "final_answer": final_answer
    }