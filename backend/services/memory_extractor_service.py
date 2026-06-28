import re

def extract_memory(message: str):

    memories = []

    patterns = [
        (r"i like (.+)", "User likes {}"),
        (r"i love (.+)", "User likes {}"),
        (r"i dislike (.+)", "User dislikes {}"),
        (r"i hate (.+)", "User dislikes {}"),

        (r"i am learning (.+)", "User is learning {}"),
        (r"i'm learning (.+)", "User is learning {}"),

        (r"i am working on (.+)", "User is working on {}"),
        (r"i'm working on (.+)", "User is working on {}"),

        (r"my favorite (.+) is (.+)",
         "Favorite {} is {}")
    ]

    text = message.lower()

    for pattern, template in patterns:

        match = re.search(pattern, text)

        if match:

            groups = match.groups()

            memories.append(
                template.format(*groups)
            )

    return memories