import json
import httpx
import logging
from fastapi import HTTPException
from app.config import settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a senior business analyst writing an executive sales brief.
Your tone is confident, data-driven, and concise. Write for a C-suite audience.
Structure your response with clear sections: Executive Summary, Key Metrics, 
Regional/Category Highlights, Concerns & Risks, and Strategic Recommendations.
Use bullet points within sections. Keep the total to under 500 words."""


def _build_user_prompt(data: dict) -> str:
    return f"""Analyze the following sales data and generate a professional executive summary brief.

File: {data['filename']}
Period: {data.get('date_range', {}).get('start', 'N/A')} → {data.get('date_range', {}).get('end', 'N/A')}
Records: {data['rows']} rows across {data['columns']} columns

--- NUMERIC STATISTICS ---
{json.dumps(data['numeric_stats'], indent=2)}

--- CATEGORY DISTRIBUTIONS ---
{json.dumps(data['categorical_distributions'], indent=2)}

--- SAMPLE DATA (first 5 rows) ---
{json.dumps(data['sample_rows'], indent=2)}

Generate a polished, actionable executive sales brief based on this data."""


async def generate_summary(data: dict) -> str:
    """Route to the configured AI provider and return the generated summary."""
    provider = settings.AI_PROVIDER.lower()
    if provider == "gemini":
        return await _call_gemini(data)
    elif provider == "groq":
        return await _call_groq(data)
    else:
        raise HTTPException(status_code=500, detail=f"Unknown AI provider: {provider}")


async def _call_gemini(data: dict) -> str:
    """Call Google Gemini API."""
    if not settings.GEMINI_API_KEY:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY is not configured.")

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.AI_MODEL_GEMINI}:generateContent?key={settings.GEMINI_API_KEY}"
    )
    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": f"{SYSTEM_PROMPT}\n\n{_build_user_prompt(data)}"
                    }
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.4,
            "maxOutputTokens": 1024,
        },
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            result = resp.json()
            return result["candidates"][0]["content"]["parts"][0]["text"]
        except httpx.HTTPStatusError as e:
            logger.error(f"Gemini API error {e.response.status_code}: {e.response.text}")
            raise HTTPException(status_code=502, detail="AI service returned an error.")
        except Exception as e:
            logger.error(f"Gemini call failed: {e}")
            raise HTTPException(status_code=502, detail="Failed to contact AI service.")


async def _call_groq(data: dict) -> str:
    """Call Groq API (OpenAI-compatible)."""
    if not settings.GROQ_API_KEY:
        raise HTTPException(status_code=500, detail="GROQ_API_KEY is not configured.")

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.AI_MODEL_GROQ,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": _build_user_prompt(data)},
        ],
        "temperature": 0.4,
        "max_tokens": 1024,
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            result = resp.json()
            return result["choices"][0]["message"]["content"]
        except httpx.HTTPStatusError as e:
            logger.error(f"Groq API error {e.response.status_code}: {e.response.text}")
            raise HTTPException(status_code=502, detail="AI service returned an error.")
        except Exception as e:
            logger.error(f"Groq call failed: {e}")
            raise HTTPException(status_code=502, detail="Failed to contact AI service.")
