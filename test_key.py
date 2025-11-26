import os
key = os.getenv("OPENAI_API_KEY")
print("Python sees key:", key[:10] + "********" if key else "NO KEY FOUND")
