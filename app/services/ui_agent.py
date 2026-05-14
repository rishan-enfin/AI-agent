import json
from openai import OpenAI
from app.core.config import settings

client = OpenAI(api_key=settings.OPENAI_API_KEY)


def generate_ui_metadata(prompt: str, count: int):
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        temperature=0.3,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": """
You generate UI metadata for hiring dashboard pages.

Return JSON:
{
  "page_type": "metric|list|summary",
  "title": "",
  "summary": "",
  "show_results": true
}
"""
            },
            {
                "role": "user",
                "content": f"Prompt: {prompt}. Count found: {count}"
            }
        ]
    )

    return json.loads(response.choices[0].message.content)