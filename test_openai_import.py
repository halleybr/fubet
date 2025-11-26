from openai import OpenAI

try:
    client = OpenAI()
    print("OpenAI client imported successfully!")
except Exception as e:
    print("Error:", e)
