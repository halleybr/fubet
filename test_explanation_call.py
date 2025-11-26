from openai import OpenAI

client = OpenAI()

sample_prediction = {
    "matchId": 12345,
    "home": "Arsenal",
    "away": "Chelsea",
    "markets": {
        "over25_goals_prob": 0.81,
        "btts_prob": 0.76,
        "corners_over95_prob": 0.63,
        "cards_over35_prob": 0.52
    }
}

prompt = f"""
You are Betopia's AI reasoning engine.

Given the following probabilities for the fixture:
{sample_prediction}

Generate a short explanation for why Over 2.5 Goals is likely.
Focus on team form, attacking profiles, defensive issues, and match context.
"""

try:
    r = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "user", "content": prompt}
        ]
    )
    print("\nExplanation:\n")
    print(r.choices[0].message.content)
except Exception as e:
    print("Error:", e)
