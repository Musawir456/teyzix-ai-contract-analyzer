"""
LLM Service Abstraction Layer
-----------------------------
Provides a single `generate(prompt, system_prompt)` interface regardless of
which underlying provider is configured (Gemini / OpenAI / Ollama). This is
what makes the rest of the app provider-agnostic and easy to swap/test.
"""
import json
import requests
from app.config import settings


class LLMService:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER.lower()

    def generate(self, prompt: str, system_prompt: str = "", json_mode: bool = False) -> str:
        """Returns raw text response from the configured LLM provider."""
        if self.provider == "gemini":
            return self._generate_gemini(prompt, system_prompt, json_mode)
        elif self.provider == "openai":
            return self._generate_openai(prompt, system_prompt, json_mode)
        elif self.provider == "ollama":
            return self._generate_ollama(prompt, system_prompt, json_mode)
        else:
            raise ValueError(f"Unknown LLM_PROVIDER '{self.provider}'")

    # ---------------- Gemini (Google AI Studio free tier) ----------------
    def _generate_gemini(self, prompt, system_prompt, json_mode):
        import google.generativeai as genai
        genai.configure(api_key=settings.GEMINI_API_KEY)
        model = genai.GenerativeModel(
            settings.GEMINI_MODEL,
            system_instruction=system_prompt or None,
            generation_config={"response_mime_type": "application/json"} if json_mode else None,
        )
        response = model.generate_content(prompt)
        return response.text

    # ---------------- OpenAI ----------------
    def _generate_openai(self, prompt, system_prompt, json_mode):
        from openai import OpenAI
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        kwargs = {}
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        response = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=messages,
            **kwargs
        )
        return response.choices[0].message.content

    # ---------------- Ollama (local models, no API key needed) ----------------
    def _generate_ollama(self, prompt, system_prompt, json_mode):
        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
        payload = {
            "model": settings.OLLAMA_MODEL,
            "prompt": full_prompt,
            "stream": False,
        }
        if json_mode:
            payload["format"] = "json"

        resp = requests.post(f"{settings.OLLAMA_BASE_URL}/api/generate", json=payload, timeout=120)
        resp.raise_for_status()
        return resp.json().get("response", "")

    @staticmethod
    def safe_json_parse(raw_text: str) -> dict:
        """LLMs sometimes wrap JSON in markdown fences - strip those before parsing."""
        cleaned = raw_text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("```")[1]
            if cleaned.startswith("json"):
                cleaned = cleaned[4:]
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            # Last resort: find the first { and last } to salvage partial JSON
            start, end = cleaned.find("{"), cleaned.rfind("}")
            if start != -1 and end != -1:
                return json.loads(cleaned[start:end + 1])
            raise


llm_service = LLMService()
