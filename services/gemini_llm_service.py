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

            print("\n" + "=" * 70)
            print("🤖 GEMINI RAW RESPONSE")
            print("=" * 70)
            print(text)
            print("=" * 70)

            data = json.loads(text)

            print("\n✅ Gemini JSON parsed successfully")

            return data

        except json.JSONDecodeError as e:

            print("\n❌ JSON Decode Error")
            print(e)

            return {
                "status": "ERROR",
                "message": "Gemini returned invalid JSON.",
                "raw_response": text if "text" in locals() else None,
            }

        except Exception as e:

            print("\n❌ Gemini Exception")
            print(str(e))

            return {
                "status": "ERROR",
                "message": str(e),
            }