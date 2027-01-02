"""可选的大模型 API 适配器（OpenAI Chat Completions 兼容协议）。

不自动调用、不参与选股/做T评分；调用方必须显式指定 provider/model。
凭据只从环境变量读取，不写入日志或回执。
"""
from __future__ import annotations

import json
import os
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

PROVIDERS = {
    "openai": {"base_url": "https://api.openai.com/v1", "key_env": "OPENAI_API_KEY"},
    "deepseek": {"base_url": "https://api.deepseek.com", "key_env": "DEEPSEEK_API_KEY"},
    "qwen": {"base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1", "key_env": "DASHSCOPE_API_KEY", "base_url_env": "DASHSCOPE_BASE_URL"},
    "moonshot": {"base_url": "https://api.moonshot.cn/v1", "key_env": "MOONSHOT_API_KEY"},
    "zhipu": {"base_url": "https://open.bigmodel.cn/api/paas/v4", "key_env": "ZHIPU_API_KEY"},
    "siliconflow": {"base_url": "https://api.siliconflow.cn/v1", "key_env": "SILICONFLOW_API_KEY"},
    "openrouter": {"base_url": "https://openrouter.ai/api/v1", "key_env": "OPENROUTER_API_KEY"},
}

class ModelProviderError(RuntimeError):
    pass

def provider_status(provider: str, environ: dict[str, str] | None = None) -> dict[str, Any]:
    env = os.environ if environ is None else environ
    cfg = PROVIDERS.get(provider)
    if not cfg:
        return {"provider": provider, "status": "unknown_provider"}
    base_url = (env.get(cfg.get("base_url_env") or (provider.upper() + "_BASE_URL")) or cfg["base_url"]).rstrip("/")
    key_present = bool((env.get(cfg["key_env"]) or "").strip())
    return {"provider": provider, "status": "configured" if key_present else "not_configured",
            "base_url": base_url, "key_env": cfg["key_env"], "credential_present": key_present}

def discover_models(provider: str, *, api_key: str | None = None,
                    base_url: str | None = None, timeout: float = 12.0,
                    opener: Callable[..., Any] | None = None,
                    environ: dict[str, str] | None = None) -> dict[str, Any]:
    """通过 OpenAI-compatible GET /models 探测模型目录；不发起计费生成请求。"""
    cfg = PROVIDERS.get(provider)
    if not cfg:
        return {"provider": provider, "status": "unknown_provider", "models": []}
    env = os.environ if environ is None else environ
    key = api_key or env.get(cfg["key_env"])
    if not key:
        return {"provider": provider, "status": "not_configured", "models": []}
    endpoint = (base_url or env.get(cfg.get("base_url_env") or (provider.upper() + "_BASE_URL"))
                or cfg["base_url"]).rstrip("/")
    req = Request(endpoint + "/models",
                  headers={"Authorization": "Bearer " + key, "Accept": "application/json"},
                  method="GET")
    send = opener or urlopen
    try:
        with send(req, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        status = {401: "auth_failed", 403: "forbidden", 404: "models_endpoint_unsupported",
                  429: "rate_limited"}.get(exc.code, f"http_error_{exc.code}")
        return {"provider": provider, "status": status, "models": [], "http_status": exc.code}
    except (URLError, TimeoutError, OSError) as exc:
        return {"provider": provider, "status": "network_error",
                "error_type": type(exc).__name__, "models": []}
    except (ValueError, UnicodeDecodeError):
        return {"provider": provider, "status": "invalid_response", "models": []}

    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        return {"provider": provider, "status": "invalid_response", "models": []}
    models = []
    for item in payload["data"]:
        if isinstance(item, dict):
            model_id = item.get("id")
            if isinstance(model_id, str):
                model_id = model_id.strip()
                if model_id and model_id not in models:
                    models.append(model_id)
    if payload["data"] and not models:
        return {"provider": provider, "status": "invalid_response", "models": []}
    return {"provider": provider, "status": "models_listed" if models else "empty_model_list",
            "models": models, "count": len(models)}


def chat_completion(provider: str, model: str, messages: list[dict[str, str]], *,
                    api_key: str | None = None, base_url: str | None = None,
                    timeout: float = 45.0, opener: Callable[..., Any] | None = None,
                    environ: dict[str, str] | None = None,
                    temperature: float | None = None,
                    max_tokens: int | None = None) -> dict[str, Any]:
    """调用指定 OpenAI-compatible chat endpoint；不做自动换模型或自动重试计费请求。"""
    cfg = PROVIDERS.get(provider)
    if not cfg:
        raise ModelProviderError("unknown_provider")
    env = os.environ if environ is None else environ
    key = api_key or env.get(cfg["key_env"])
    if not key:
        raise ModelProviderError("provider_not_configured")
    endpoint = (base_url or env.get(cfg.get("base_url_env") or (provider.upper() + "_BASE_URL")) or cfg["base_url"]).rstrip("/")
    body: dict[str, Any] = {"model": model, "messages": messages}
    if temperature is not None:
        body["temperature"] = temperature
    if max_tokens is not None:
        body["max_tokens"] = max_tokens
    req = Request(endpoint + "/chat/completions",
                  data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                  headers={"Authorization": "Bearer " + key,
                           "Content-Type": "application/json"},
                  method="POST")
    send = opener or urlopen
    try:
        with send(req, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise ModelProviderError(f"http_error_{exc.code}") from None
    except (URLError, TimeoutError, OSError) as exc:
        raise ModelProviderError(type(exc).__name__) from None
    except (ValueError, UnicodeDecodeError) as exc:
        raise ModelProviderError("invalid_json_response") from None
    choices = payload.get("choices") or []
    if not choices:
        raise ModelProviderError("empty_choices")
    message = choices[0].get("message") or {}
    return {"provider": provider, "model": payload.get("model", model),
            "content": message.get("content"), "finish_reason": choices[0].get("finish_reason"),
            "usage": payload.get("usage"), "request_id": payload.get("id")}
