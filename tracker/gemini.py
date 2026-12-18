import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


# Send monthly budget totals to Gemini and return its plain-text advice.
def generate_saving_tips(month_name, year, income, spent, categories):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise ValueError("Add your Gemini API key to the GEMINI_API_KEY line in .env first.")

    model = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash").strip()
    category_lines = "\n".join(
        f"- {category['name']}: {category['total']}"
        for category in categories
    )
    prompt = (
        "You are a friendly budget coach. Give 3 to 5 simple, practical ways "
        "to reduce expenses based only on this budget. Keep the tone kind, "
        "avoid judgment, and do not assume the user can change essential bills. "
        "Use short bullet points.\n\n"
        f"Month: {month_name} {year}\n"
        f"Monthly income: {income}\n"
        f"Total spent: {spent}\n"
        "Spending by category:\n"
        f"{category_lines}"
    )
    request_body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.7, "maxOutputTokens": 500},
    }).encode("utf-8")
    request = Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        data=request_body,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=30) as response:
            response_data = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise RuntimeError(
            f"Gemini returned an error (HTTP {error.code}). Check your API key and model setting."
        ) from error
    except (URLError, TimeoutError) as error:
        raise RuntimeError("Could not connect to Gemini. Check your internet connection and try again.") from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise RuntimeError("Gemini returned an unreadable response. Please try again.") from error

    try:
        response_parts = response_data["candidates"][0]["content"]["parts"]
        answer_parts = [
            part["text"]
            for part in response_parts
            if "text" in part and not part.get("thought")
        ]
        answer = "\n".join(answer_parts).strip()
        if not answer:
            raise ValueError("The response did not contain user-facing text.")
        return answer
    except (KeyError, IndexError, TypeError, AttributeError, ValueError) as error:
        raise RuntimeError("Gemini did not return any tips. Please try again.") from error
