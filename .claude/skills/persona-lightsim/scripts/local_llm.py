#!/usr/bin/env python3
"""구독제 없는 100% 로컬 OpenAI-호환 LLM 클라이언트 (LM Studio · llama-server · Ollama).

표준 라이브러리(urllib.request)만 사용한다. 외부 유료 API 키나 Claude/Codex 구독이 전혀 필요 없다.
우선순위 자동 탐색:
  1. 환경변수 `LOCAL_LLM_BASE_URL` (명시 지정 시)
  2. LM Studio 기본 포트 (`http://127.0.0.1:1234/v1`)
  3. llama-server 기본 포트 (`http://127.0.0.1:8080/v1`)
  4. Ollama OpenAI 호환 포트 (`http://127.0.0.1:11434/v1`)

Qwen3 등 추론 태그(`<think>...</think>`)를 출력하는 로컬 모델 응답을 자동 정제하며,
JSON 스키마 추출·재시도를 내장한다.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_CANDIDATES = [
    ("lmstudio", "http://127.0.0.1:1234/v1"),
    ("llama_server", "http://127.0.0.1:8080/v1"),
    ("ollama", "http://127.0.0.1:11434/v1"),
]

THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
CODE_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


def strip_thinking(text: str) -> str:
    """Qwen3/DeepSeek-R1 등 로컬 추론 모델의 <think> 블록 제거."""
    cleaned = THINK_RE.sub("", text or "").strip()
    return cleaned


def extract_json_payload(text: str) -> Any:
    """로컬 모델 출력에서 JSON 객체 또는 배열을 안전하게 파싱."""
    cleaned = strip_thinking(text)
    if not cleaned:
        raise ValueError("빈 모델 응답")
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    m = CODE_FENCE_RE.search(cleaned)
    if m:
        try:
            return json.loads(m.group(1).strip())
        except json.JSONDecodeError:
            pass

    # 가장 바깥쪽 { ... } 또는 [ ... ] 탐색
    for open_ch, close_ch in (("{", "}"), ("[", "]")):
        start = cleaned.find(open_ch)
        end = cleaned.rfind(close_ch)
        if start != -1 and end > start:
            try:
                return json.loads(cleaned[start : end + 1])
            except json.JSONDecodeError:
                continue
    raise ValueError(f"JSON 파싱 실패: {cleaned[:160]}")


def _http_json(
    url: str,
    payload: Optional[Dict[str, Any]] = None,
    timeout: float = 5.0,
    api_key: str = "local",
) -> Dict[str, Any]:
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def probe_endpoint(base_url: str, timeout: float = 2.0) -> Tuple[bool, List[str]]:
    url = base_url.rstrip("/") + "/models"
    try:
        res = _http_json(url, payload=None, timeout=timeout)
        models = [m.get("id") for m in res.get("data", []) if isinstance(m, dict) and m.get("id")]
        # 임베딩 전용 모델은 채팅 후보에서 후순위로 민다
        chat_models = [m for m in models if "embed" not in m.lower()] or models
        return True, chat_models
    except Exception:
        return False, []


def detect_local_llm(
    explicit_url: Optional[str] = None,
    explicit_model: Optional[str] = None,
) -> Dict[str, Any]:
    """실행 중인 로컬 LLM 서버와 모델을 자동 탐색한다."""
    env_url = explicit_url or os.environ.get("LOCAL_LLM_BASE_URL")
    env_model = explicit_model or os.environ.get("LOCAL_LLM_MODEL")

    candidates = []
    if env_url:
        candidates.append(("custom", env_url))
    candidates.extend(DEFAULT_CANDIDATES)

    checked = []
    for name, url in candidates:
        ok, models = probe_endpoint(url)
        checked.append({"backend": name, "base_url": url, "online": ok, "models": models})
        if ok:
            chosen = env_model or (models[0] if models else "local-model")
            return {
                "available": True,
                "backend": name,
                "base_url": url.rstrip("/"),
                "model": chosen,
                "models": models,
                "checked": checked,
            }

    return {
        "available": False,
        "backend": None,
        "base_url": env_url or "http://127.0.0.1:1234/v1",
        "model": env_model or "qwen/qwen3-8b",
        "models": [],
        "checked": checked,
        "hint": (
            "로컬 LLM 서버가 켜져 있지 않습니다. 다음 중 하나로 즉시 시작하세요:\n"
            "  1) LM Studio: `lms server start` 후 `lms load qwen/qwen3-8b`\n"
            "  2) llama.cpp: `llama-server -m <gguf경로> --port 8080`\n"
            "  3) Ollama:    `ollama serve`"
        ),
    }


class LocalLLMClient:
    """로컬 OpenAI-호환 채팅 클라이언트 (구독제·외부 API 무의존)."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.4,
        timeout: float = 180.0,
    ):
        info = detect_local_llm(explicit_url=base_url, explicit_model=model)
        if not info["available"] and not base_url:
            raise RuntimeError(info["hint"])
        self.base_url = (base_url or info["base_url"]).rstrip("/")
        self.model = model or info["model"]
        self.temperature = temperature
        self.timeout = timeout
        self.backend = info.get("backend") or "custom"

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: int = 1200,
    ) -> str:
        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature if temperature is None else temperature,
            "max_tokens": max_tokens,
        }
        res = _http_json(
            f"{self.base_url}/chat/completions",
            payload=payload,
            timeout=self.timeout,
        )
        choices = res.get("choices") or []
        if not choices:
            raise RuntimeError(f"로컬 모델 응답에 choices가 없습니다: {res}")
        content = choices[0].get("message", {}).get("content", "")
        return strip_thinking(content)

    def chat_json(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 1600,
        retries: int = 2,
    ) -> Any:
        last_err: Optional[Exception] = None
        msgs = list(messages)
        for attempt in range(retries + 1):
            raw = self.chat(msgs, temperature=0.2 if attempt > 0 else self.temperature, max_tokens=max_tokens)
            try:
                return extract_json_payload(raw)
            except Exception as exc:
                last_err = exc
                msgs = list(messages) + [
                    {"role": "assistant", "content": raw[:400]},
                    {
                        "role": "user",
                        "content": "방금 출력이 유효한 JSON이 아닙니다. 설명이나 마크다운 없이 오직 유효한 JSON만 출력하세요.",
                    },
                ]
        raise RuntimeError(f"로컬 LLM JSON 출력 실패({retries+1}회 시도): {last_err}")


if __name__ == "__main__":
    print(json.dumps(detect_local_llm(), ensure_ascii=False, indent=2))
