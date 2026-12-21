import base64
import logging

import httpx

from app.core.config import get_settings


logger = logging.getLogger(__name__)
NO_TEXT_FOUND = "NO_READABLE_TEXT_FOUND"


async def extract_image_text(image_data: bytes) -> str:
    settings = get_settings()
    url = (
        f"{settings.gemini_api_base_url.rstrip('/')}/"
        f"{settings.gemini_model_name}:generateContent"
    )
    prompt = (
        "Transcribe all readable text in this image exactly, preserving its "
        "wording and line breaks. Do not summarize, translate, or answer "
        "questions. If there is no readable text, reply exactly "
        f"{NO_TEXT_FOUND}."
    )
    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": prompt},
                    {
                        "inlineData": {
                            "mimeType": "image/png",
                            "data": base64.b64encode(image_data).decode("ascii"),
                        }
                    },
                ],
            }
        ],
        "generationConfig": {"temperature": 0},
    }

    try:
        async with httpx.AsyncClient(timeout=settings.gemini_timeout_seconds) as client:
            response = await client.post(
                url,
                params={"key": settings.gemini_api_key},
                json=payload,
            )
    except httpx.TimeoutException as exc:
        logger.warning("Image OCR request timed out.")
        raise RuntimeError("Image text extraction timed out.") from exc
    except httpx.RequestError as exc:
        logger.warning("Image OCR service request failed.")
        raise RuntimeError("Image text extraction is temporarily unavailable.") from exc

    if response.is_error:
        logger.error("Gemini image OCR returned HTTP %s.", response.status_code)
        raise RuntimeError("Image text extraction is temporarily unavailable.")

    try:
        text = response.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        logger.error("Gemini image OCR returned an unreadable response.")
        raise RuntimeError("Image text extraction returned an invalid response.") from exc

    if not text or NO_TEXT_FOUND in text:
        return ""
    return text
