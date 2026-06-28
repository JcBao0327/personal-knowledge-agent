from search import search_relevant_chunks_chroma
from services.memory_service import get_recent_summaries
def execute_task(task, user_message: str):

    """

    Execute one planned task based on tool name.

    """

    tool_name = task.get("tool")
    task_name = task.get("task")
    query = task.get("query", user_message)
    if tool_name == "search":
        results = search_relevant_chunks_chroma(
            query=query,
            top_k=3
        )
        return {
            "task": task_name,
            "tool": tool_name,
            "query": query,
            "result": results
        }

    elif tool_name == "memory":
        recent_summaries = get_recent_summaries(limit=3)

        return {
            "task": task_name,
            "tool": tool_name,
            "query": query,
            "result": recent_summaries
        }
    elif tool_name == "chat":
        return {
            "task": task_name,
            "tool": tool_name,
            "query": query,
            "result": "Ready to generate final answer"
        }

    return {
        "task": task_name,
        "tool": tool_name,
        "query": query,
        "result": None,
        "error": "Unknown tool"
    }

def execute_tasks(tasks, user_message: str):
    """
    Execute all planned tasks.
    """
    results = []
    for task in tasks:
        result = execute_task(
            task=task,
            user_message=user_message
        )
        results.append(result)
    return results