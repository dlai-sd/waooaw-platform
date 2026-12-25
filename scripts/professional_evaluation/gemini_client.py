# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md Increment 2 (prompt-level intelligence evaluation, WC227-R010)
# Constitutional basis: C-059 (Implementation Traceability)
"""A ``ModelClient`` for the Gemini API that charges the evaluation ledger from the measured token usage of every call.

The ledger cap is checked before each call and the measured cost is recorded after it, so a run cannot pass its cap. A call that timed out after
it was sent may have been paid: it is charged at the per-call ceiling and labelled unsettled, never dropped. The key is read from the
environment only and never written to a record.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from .budget import EvaluationBudget

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
KEY_ENV = "GEMINI_API_KEY"
PROVIDER = "google-gemini-api"
# List prices in USD per million tokens (Gemini API paid tier standard, read from the provider pricing page on 2026-12-24) and the exchange rate used for the ledger; the
# measured token counts are recorded beside every cost so the cost can be recomputed from the provider's invoice.
PRICES_USD_PER_MILLION = {
    "gemini-3.6-flash": (0.75, 3.75),
    "gemini-3.8-flash": (0.75, 3.75),
}  # until 2026-12-31; both double from 2027-01-01
USD_INR = 90.0


class ModelNotConfiguredError(RuntimeError):
    pass


@dataclass(frozen=True)
class Usage:
    input_tokens: int
    output_tokens: int
    thought_tokens: int
    cached_tokens: int = 0  # recorded only: the ledger still charges every input token at the full price, so a cache discount never lowers a recorded cost


Transport = Callable[[str, bytes, Mapping[str, str], float], Mapping[str, Any]]


def _post(url: str, body: bytes, headers: Mapping[str, str], timeout: float) -> Mapping[str, Any]:
    request = urllib.request.Request(url, data=body, method="POST", headers=dict(headers))  # noqa: S310
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
        return json.loads(response.read())


def cost_paise(model: str, usage: Usage) -> float:
    """Paise for one call: input tokens at the input price, output and thinking tokens at the output price."""
    input_price, output_price = PRICES_USD_PER_MILLION[model]
    dollars = (usage.input_tokens * input_price + (usage.output_tokens + usage.thought_tokens) * output_price) / 1_000_000
    return dollars * USD_INR * 100


class GeminiModelClient:
    def __init__(
        self,
        budget: EvaluationBudget,
        *,
        model: str = "gemini-3.6-flash",
        ceiling_paise: float = 40.0,
        max_output_tokens: int = 1024,
        temperature: float = 0.7,
        json_response: bool = False,
        timeout: float = 60.0,
        transport: Transport = _post,
        sleep: Callable[[float], None] = time.sleep,
        environ: Mapping[str, str] | None = None,
    ) -> None:
        key = (os.environ if environ is None else environ).get(KEY_ENV, "")
        if not key:
            raise ModelNotConfiguredError(f"{KEY_ENV} is not set")
        if model not in PRICES_USD_PER_MILLION:
            raise ModelNotConfiguredError(f"no price is recorded for {model}; the ledger cannot charge it")
        self._key = key
        self._budget = budget
        self.model = model
        self.provider = PROVIDER
        self._ceiling = ceiling_paise
        self._max_output = max_output_tokens
        self._temperature = temperature
        self._json = json_response
        self._timeout = timeout
        self._transport = transport
        self._sleep = sleep
        self.calls: list[dict[str, Any]] = []

    def __repr__(self) -> str:
        return f"GeminiModelClient({self.model})"

    def derive(self, **overrides: Any) -> GeminiModelClient:
        """Another client on the same budget, key and transport with some settings changed (a classifier call wants no sampling heat and a short answer)."""
        settings: dict[str, Any] = {
            "model": self.model,
            "ceiling_paise": self._ceiling,
            "max_output_tokens": self._max_output,
            "temperature": self._temperature,
            "json_response": self._json,
            "timeout": self._timeout,
            "transport": self._transport,
            "sleep": self._sleep,
            "environ": {KEY_ENV: self._key},
            **overrides,
        }
        child = GeminiModelClient(self._budget, **settings)
        child.calls = self.calls  # one record of every call of the run, whichever client made it
        return child

    def complete(self, system: str, messages: list[dict[str, str]]) -> str:
        body = json.dumps(
            {
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [
                    {"role": "model" if item["role"] == "assistant" else "user", "parts": [{"text": item["content"]}]}
                    for item in messages
                ],
                "generationConfig": {
                    "temperature": self._temperature,
                    "maxOutputTokens": self._max_output,
                    "thinkingConfig": {"thinkingBudget": 0},
                    **({"responseMimeType": "application/json"} if self._json else {}),
                },
            },
            ensure_ascii=False,
        ).encode()
        headers = {"Content-Type": "application/json", "x-goog-api-key": self._key}
        url = ENDPOINT.format(model=self.model)
        self._budget.assert_headroom(self._ceiling)
        started = time.monotonic()
        for attempt in range(1, 4):
            try:
                answer = self._transport(url, body, headers, self._timeout)
            except urllib.error.HTTPError as error:
                if error.code in (429, 500, 503) and attempt < 3:
                    self._sleep(2.0 * attempt)
                    continue
                raise
            except (TimeoutError, urllib.error.URLError):
                # The request left; whether it was paid is unknown, so the ceiling is charged and the call is labelled unsettled.
                self._budget.charge_cost(self._ceiling, provider=self.provider, model=self.model, turn_ref="unsettled")
                self.calls.append({"unsettled": True, "chargedPaise": self._ceiling})
                raise
            usage = _usage(answer)
            paise = cost_paise(self.model, usage)
            self.calls.append(
                {
                    "inputTokens": usage.input_tokens,
                    "outputTokens": usage.output_tokens,
                    "thoughtTokens": usage.thought_tokens,
                    "cachedTokens": usage.cached_tokens,
                    "costPaise": round(paise, 4),
                    "latencyMs": round((time.monotonic() - started) * 1000, 1),
                }
            )
            self._budget.charge_cost(paise, provider=self.provider, model=self.model)
            return _text(answer)
        raise RuntimeError("unreachable")


def _usage(answer: Mapping[str, Any]) -> Usage:
    meta = answer.get("usageMetadata") or {}
    return Usage(
        int(meta.get("promptTokenCount", 0)),
        int(meta.get("candidatesTokenCount", 0)),
        int(meta.get("thoughtsTokenCount", 0)),
        int(meta.get("cachedContentTokenCount", 0)),
    )


def _text(answer: Mapping[str, Any]) -> str:
    candidates = answer.get("candidates") or []
    parts = (candidates[0].get("content") or {}).get("parts") or [] if candidates else []
    return "".join(str(part.get("text", "")) for part in parts).strip()
