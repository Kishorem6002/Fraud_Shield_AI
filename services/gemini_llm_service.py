import json
import os

import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()


class GeminiLLMService:
    """
    Gemini LLM Service

    Compatible with GroqLLMService interface.

    Usage:
        service = GeminiLLMService()

        response = service.generate(
            prompt=prompt
        )
    """

    def __init__(
        self,
        model: str = "gemini-2.5-flash",
        temperature: float = 0.2,
    ):
        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in .env")

        genai.configure(api_key=api_key)

        self.model = genai.GenerativeModel(model)

        self.generation_config = genai.types.GenerationConfig(
            temperature=temperature,
            response_mime_type="application/json",
        )

    def generate(self, prompt: str):
        """
        Generate JSON response from Gemini.
        """

        try:
            response = self.model.generate_content(
                prompt,
                generation_config=self.generation_config,
            )

            text = response.text.strip()

            return json.loads(text)

        except json.JSONDecodeError:
            return {
                "status": "ERROR",
                "message": "Gemini returned invalid JSON.",
                "raw_response": text if "text" in locals() else None,
            }

        except Exception as e:
            return {
                "status": "ERROR",
                "message": str(e),
            }