def run_tool(tool_name, query):

    if tool_name == "search":

        return search_knowledge(query)

    elif tool_name == "memory":

        return search_memory(query)

    elif tool_name == "chat":

        return chat_llm(query)

    return "Unknown Tool"