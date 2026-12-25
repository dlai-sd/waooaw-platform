# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md Increment 2 (second-provider evaluation, LLM independence)
# Constitutional basis: C-059 (Implementation Traceability)
"""A ``ModelClient`` for OpenAI chat models, built on the AI Runtime's own hosted adapter (request shape, host and response parsing are the adapter's), so the
evaluation reaches a second provider through the abstraction the platform already has and carries no provider-specific business logic: the same layers, the same
runtime, the same scenarios, the same judge. The only things added here are the system role (the adapter sends one user message), the sampling settings and the
ledger charge from measured usage.

Nothing runs until the Founder has put OPENAI_API_KEY in the environment and confirmed the rates (OPENAI_RATES_CONFIRMED=1): the rates below are the list prices
the AI Runtime team recorded and are not assumed to be current. A missing key or an unconfirmed rate refuses the run before any call is made.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from .budget import EvaluationBudget
from .gemini_client import USD_INR, ModelNotConfiguredError, Transport, _post

KEY_ENV = "OPENAI_API_KEY"
RATES_CONFIRMED_ENV = "OPENAI_RATES_CONFIRMED"
PROVIDER = "openai"
# USD per million tokens (input, output): to be confirmed by the Founder against the provider's price page before any paid run.
PRICES_USD_PER_MILLION = {"gpt-4o-mini": (0.15, 0.60), "gpt-6.1-terra": (1.0, 5.0)}
# Models that accept only the default sampling temperature (verified by a live probe on 2026-12-25: any other value is HTTP 400): none is sent.
DEFAULT_TEMPERATURE_ONLY = {"gpt-6.1-terra"}
AIR_PROVIDERS = Path(__file__).resolve().parents[2] / "src/ai-runtime"


def _adapter() -> Any:
    if str(AIR_PROVIDERS) not in sys.path:
        sys.path.append(str(AIR_PROVIDERS))
    from providers.hosted.openai import OpenAIHostedAdapter

    return OpenAIHostedAdapter()


def cost_paise(model: str, input_tokens: int, output_tokens: int) -> float:
    input_price, output_price = PRICES_USD_PER_MILLION[model]
    return (input_tokens * input_price + output_tokens * output_price) / 1_000_000 * USD_INR * 100


class OpenAIModelClient:
    def __init__(
        self,
        budget: EvaluationBudget,
        *,
        model: str = "gpt-4o-mini",
        ceiling_paise: float = 40.0,
        max_output_tokens: int = 1024,
        temperature: float = 0.7,
        json_response: bool = False,
        timeout: float = 60.0,
        transport: Transport = _post,
        sleep: Callable[[float], None] = time.sleep,
        environ: Mapping[str, str] | None = None,
    ) -> None:
        env = os.environ if environ is None else environ
        key = env.get(KEY_ENV, "")
        if not key:
            raise ModelNotConfiguredError(f"{KEY_ENV} is not set: the Founder has to provide the OpenAI key")
        if env.get(RATES_CONFIRMED_ENV) != "1":
            raise ModelNotConfiguredError(
                f"{RATES_CONFIRMED_ENV} is not 1: the Founder has to confirm the model rates before a paid run"
            )
        if model not in PRICES_USD_PER_MILLION:
            raise ModelNotConfiguredError(f"no price is recorded for {model}; the ledger cannot charge it")
        self._key, self._budget, self.model, self.provider = key, budget, model, PROVIDER
        self._ceiling, self._max_output, self._temperature, self._json = (
            ceiling_paise,
            max_output_tokens,
            temperature,
            json_response,
        )
        self._timeout, self._transport, self._sleep, self._environ = timeout, transport, sleep, dict(env)
        self._adapter = _adapter()
        self.calls: list[dict[str, Any]] = []

    def __repr__(self) -> str:
        return f"OpenAIModelClient({self.model})"

    def derive(self, **overrides: Any) -> OpenAIModelClient:
        settings: dict[str, Any] = {
            "model": self.model,
            "ceiling_paise": self._ceiling,
            "max_output_tokens": self._max_output,
            "temperature": self._temperature,
            "json_response": self._json,
            "timeout": self._timeout,
            "transport": self._transport,
            "sleep": self._sleep,
            "environ": self._environ,
            **overrides,
        }
        child = OpenAIModelClient(self._budget, **settings)
        child.calls = self.calls
        return child

    def complete(self, system: str, messages: list[dict[str, str]]) -> str:
        url, headers, body = self._adapter.build_request(self._key, "", self.model, self._max_output)
        body = {
            **body,
            "messages": [
                {"role": "system", "content": system},
                *(
                    {"role": "assistant" if item["role"] == "assistant" else "user", "content": item["content"]}
                    for item in messages
                ),
            ],
            **({} if self.model in DEFAULT_TEMPERATURE_ONLY else {"temperature": self._temperature}),
            **({"response_format": {"type": "json_object"}} if self._json else {}),
        }
        payload = json.dumps(body, ensure_ascii=False).encode()
        self._budget.assert_headroom(self._ceiling)
        started = time.monotonic()
        for attempt in range(1, 4):
            try:
                data = self._transport(url, payload, headers, self._timeout)
            except urllib.error.HTTPError as error:
                if error.code in (429, 500, 503) and attempt < 3:
                    self._sleep(2.0 * attempt)
                    continue
                raise
            except (TimeoutError, urllib.error.URLError):
                self._budget.charge_cost(self._ceiling, provider=self.provider, model=self.model, turn_ref="unsettled")
                self.calls.append({"unsettled": True, "chargedPaise": self._ceiling})
                raise
            completion = self._adapter.parse(data, self.model)
            usage = data.get("usage") or {}
            cached = int((usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0)
            # completion_tokens already includes the reasoning tokens, which are billed as output: the charge uses it whole and the reasoning share is recorded.
            thought = int((usage.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)
            paise = cost_paise(self.model, int(completion.input_tokens or 0), int(completion.output_tokens or 0))
            self.calls.append(
                {
                    "inputTokens": int(completion.input_tokens or 0),
                    "outputTokens": int(completion.output_tokens or 0),
                    "thoughtTokens": thought,
                    "finishReason": str((data.get("choices") or [{}])[0].get("finish_reason") or ""),
                    "cachedTokens": cached,
                    "costPaise": round(paise, 4),
                    "latencyMs": round((time.monotonic() - started) * 1000, 1),
                }
            )
            self._budget.charge_cost(paise, provider=self.provider, model=self.model)
            return str(completion.text).strip()
        raise RuntimeError("unreachable")
