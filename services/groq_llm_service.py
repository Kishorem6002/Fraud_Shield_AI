import os

from dotenv import load_dotenv
from groq import Groq

# Load environment variables
load_dotenv()


class GroqLLMService:
    """
    Wrapper around the Groq API.

    Provides a single interface for all AI agents.
    """

    def __init__(self):

        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            raise ValueError("GROQ_API_KEY not found in .env")

        self.client = Groq(
            api_key=api_key,
            timeout=30.0,
            max_retries=2,
        )

        # Default model
        self.model = "llama-3.3-70b-versatile"

    def invoke(self, prompt: str) -> str:
        """
        Send a prompt to Groq and return the generated text.
        """

        response = self.client.chat.completions.create(

            model=self.model,

            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            temperature=0.2,

            max_tokens=2048,

            response_format={"type": "json_object"}

        )

        return response.choices[0].message.content.strip()
