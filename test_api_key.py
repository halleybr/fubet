import requests
r = requests.get(
    "https://v3.football.api-sports.io/status",
    headers={"x-apisports-key": "630aac264ef27676e498d4f4edc212e0"}
)
print("Status code:", r.status_code)
print("Response text:", r.text)
