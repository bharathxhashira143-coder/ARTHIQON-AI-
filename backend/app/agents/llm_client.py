from __future__ import annotations

from typing import Any, Dict, Optional

import httpx

from app.core.config import get_settings


class LLMClient:
    """Configurable LLM client supporting local Ollama and OpenAI-compatible APIs.
    Never fabricates model responses when the provider is offline.
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    def check_status(self, provider: Optional[str] = None, model: Optional[str] = None) -> Dict[str, Any]:
        prov = (provider or self.settings.AI_PROVIDER).lower()
        target_model = model or (
            self.settings.OLLAMA_MODEL if prov == "ollama" else self.settings.OPENAI_MODEL
        )

        if prov == "ollama":
            try:
                with httpx.Client(timeout=2.5) as client:
                    resp = client.get(f"{self.settings.OLLAMA_BASE_URL.rstrip('/')}/api/tags")
                if resp.status_code == 200:
                    models = [m.get("name", "") for m in resp.json().get("models", [])]
                    return {
                        "provider": "ollama",
                        "online": True,
                        "base_url": self.settings.OLLAMA_BASE_URL,
                        "configured_model": target_model,
                        "available_models": models,
                        "mode": "llm_connected",
                        "message": f"Connected to Ollama ({len(models)} model(s) installed).",
                    }
            except Exception as exc:
                return {
                    "provider": "ollama",
                    "online": False,
                    "base_url": self.settings.OLLAMA_BASE_URL,
                    "configured_model": target_model,
                    "available_models": [],
                    "mode": "deterministic_fallback",
                    "message": f"Ollama unreachable at {self.settings.OLLAMA_BASE_URL}. Running verified deterministic workflows (no fabricated LLM text). Details: {exc.__class__.__name__}",
                }

        if prov == "openai":
            has_key = bool(self.settings.OPENAI_API_KEY)
            return {
                "provider": "openai",
                "online": has_key,
                "base_url": self.settings.OPENAI_BASE_URL,
                "configured_model": target_model,
                "available_models": [target_model] if has_key else [],
                "mode": "llm_connected" if has_key else "deterministic_fallback",
                "message": "OpenAI-compatible API key configured." if has_key else "OPENAI_API_KEY not configured. Running deterministic workflows.",
            }

        return {
            "provider": prov,
            "online": False,
            "configured_model": target_model,
            "available_models": [],
            "mode": "deterministic_fallback",
            "message": "Unknown provider. Using deterministic workflows.",
        }

    def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        provider: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Attempt live LLM call. Returns {'used_llm': False, 'text': None} if offline."""
        prov = (provider or self.settings.AI_PROVIDER).lower()
        target_model = model or (
            self.settings.OLLAMA_MODEL if prov == "ollama" else self.settings.OPENAI_MODEL
        )
        req_timeout = timeout or self.settings.AI_REQUEST_TIMEOUT_SECONDS

        if prov == "ollama":
            try:
                with httpx.Client(timeout=min(req_timeout, 12)) as client:
                    resp = client.post(
                        f"{self.settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate",
                        json={
                            "model": target_model,
                            "system": system_prompt,
                            "prompt": prompt,
                            "stream": False,
                        },
                    )
                if resp.status_code == 200:
                    data = resp.json()
                    return {
                        "used_llm": True,
                        "engine_mode": "ollama",
                        "model": target_model,
                        "text": data.get("response", "").strip(),
                    }
            except Exception:
                return {"used_llm": False, "engine_mode": "deterministic", "text": None}

        if prov == "openai" and self.settings.OPENAI_API_KEY:
            try:
                with httpx.Client(timeout=req_timeout) as client:
                    resp = client.post(
                        f"{self.settings.OPENAI_BASE_URL.rstrip('/')}/chat/completions",
                        headers={"Authorization": f"Bearer {self.settings.OPENAI_API_KEY}"},
                        json={
                            "model": target_model,
                            "messages": [
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": prompt},
                            ],
                            "temperature": 0.2,
                        },
                    )
                if resp.status_code == 200:
                    data = resp.json()
                    content = data["choices"][0]["message"]["content"]
                    return {
                        "used_llm": True,
                        "engine_mode": "openai",
                        "model": target_model,
                        "text": content.strip(),
                    }
            except Exception:
                return {"used_llm": False, "engine_mode": "deterministic", "text": None}

        return {"used_llm": False, "engine_mode": "deterministic", "text": None}

    def chat(
        self,
        messages: list[Dict[str, str]],
        system_prompt: str = "",
        provider: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Multi-turn conversational chat via Ollama /api/chat or OpenAI /chat/completions.
        Never fabricates LLM responses when the provider is offline.
        """
        prov = (provider or self.settings.AI_PROVIDER).lower()
        target_model = model or (
            self.settings.OLLAMA_MODEL if prov == "ollama" else self.settings.OPENAI_MODEL
        )
        req_timeout = timeout or self.settings.AI_REQUEST_TIMEOUT_SECONDS
        full_messages = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages[-12:])

        if prov == "ollama":
            try:
                with httpx.Client(timeout=min(req_timeout, 25)) as client:
                    resp = client.post(
                        f"{self.settings.OLLAMA_BASE_URL.rstrip('/')}/api/chat",
                        json={
                            "model": target_model,
                            "messages": full_messages,
                            "stream": False,
                        },
                    )
                if resp.status_code == 200:
                    data = resp.json()
                    text = (data.get("message") or {}).get("content", "").strip()
                    if text:
                        return {
                            "used_llm": True,
                            "engine_mode": "ollama",
                            "model": target_model,
                            "text": text,
                        }
            except Exception:
                return {"used_llm": False, "engine_mode": "grounded_fallback", "model": target_model, "text": None}

        if prov == "openai" and self.settings.OPENAI_API_KEY:
            try:
                with httpx.Client(timeout=req_timeout) as client:
                    resp = client.post(
                        f"{self.settings.OPENAI_BASE_URL.rstrip('/')}/chat/completions",
                        headers={"Authorization": f"Bearer {self.settings.OPENAI_API_KEY}"},
                        json={
                            "model": target_model,
                            "messages": full_messages,
                            "temperature": 0.3,
                        },
                    )
                if resp.status_code == 200:
                    data = resp.json()
                    text = data["choices"][0]["message"]["content"].strip()
                    if text:
                        return {
                            "used_llm": True,
                            "engine_mode": "openai",
                            "model": target_model,
                            "text": text,
                        }
            except Exception:
                return {"used_llm": False, "engine_mode": "grounded_fallback", "model": target_model, "text": None}

        return {"used_llm": False, "engine_mode": "grounded_fallback", "model": target_model, "text": None}


llm_client = LLMClient()
