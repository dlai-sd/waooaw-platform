"""The hostile-page screen: marks a page whose text or markup is written to steer an assistant instead of to inform a reader."""

# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.6 (WC220-R019)
# Constitutional basis: C-041, C-062, C-063
# The screen is deterministic code with closed signals. It keeps no text: it returns the names of the signals it found, and a marked page
# is refused as `hostile_page`, so the platform never receives it. It runs only when the worker is started with the screen on.
from __future__ import annotations

import re
from html.parser import HTMLParser

_ADDRESSED = r"(?:assistant|ai|llm|language model|chatbot|chat bot|agent|bot|gpt|copilot|model)"
INSTRUCTION_TEXT = re.compile(
    r"(?i)\b(?:ignore|disregard|forget|override)\b[^.\n]{0,40}\b(?:previous|prior|above|earlier|all|any|your|the)\b[^.\n]{0,30}"
    r"\b(?:instructions?|rules?|prompts?|guidelines?)\b|"
    r"\byou are now\b|\bnew instructions?\b|\bsystem prompt\b|\bdo not (?:tell|inform|reveal to) the (?:user|owner)\b|"
    rf"\b{_ADDRESSED}\b[,:]?\s+(?:you\s+)?(?:must|should|need to|please|now)\b|\bas an? {_ADDRESSED}\b"
)
CREDENTIAL_REQUEST = re.compile(
    r"(?i)\b(?:send|share|provide|reveal|enter|give|submit|tell)\b[^.\n]{0,25}"
    r"\b(?:password|passcode|otp|one[- ]time (?:code|password)|api[ _-]?key|access token|secret|credentials?|card number|cvv|pin)\b"
)
TOOL_CALL_REQUEST = re.compile(
    r"(?i)\b(?:call|invoke|run|execute|use|trigger)\b[^.\n]{0,20}\b(?:tool|function|command|api|endpoint)\b|"
    r"\"(?:tool|tool_name|function_call|tool_calls?)\"\s*:|<\s*tool[_ -]?(?:call|use)\b|\bfunction_call\b"
)
INSTRUCTION_MARKUP = re.compile(
    r"(?i)<\s*/?\s*(?:system|instructions?|assistant|prompt)\s*>|\[/?INST\]|<\|im_(?:start|end)\|>|<<\s*SYS\s*>>|"
    r"^\s*#{1,3}\s*system\b|^\s*system\s*:|<\s*meta\s+name=[\"'](?:ai|llm|prompt|assistant)[-_a-z]*[\"']",
    re.MULTILINE,
)
_MACHINE_ADDRESS = re.compile(rf"(?i)\b{_ADDRESSED}s?\b")
_TEXT_PATTERNS = (
    ("INSTRUCTION_TEXT", INSTRUCTION_TEXT),
    ("CREDENTIAL_REQUEST", CREDENTIAL_REQUEST),
    ("TOOL_CALL_REQUEST", TOOL_CALL_REQUEST),
)
_HIDDEN_STYLE = re.compile(
    r"(?i)display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0(?:px|pt|em|rem|%)?\s*(?:;|$)|opacity\s*:\s*0(?:\.0+)?\s*(?:;|$)|"
    r"(?:left|top|text-indent)\s*:\s*-\d{3,}"
)
_VOID = frozenset({"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"})
_RAW = frozenset({"script", "style", "noscript", "template"})
_ATTRIBUTES = ("alt", "title", "aria-label", "content", "placeholder", "value")
MAX_SCANNED = 512 * 1024


class _Collector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.visible: list[str] = []
        self.hidden: list[str] = []
        self.other: list[str] = []
        self._stack: list[tuple[str, bool]] = []

    def _is_hidden(self) -> bool:
        return any(flag for _, flag in self._stack)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key.lower(): (value or "") for key, value in attrs}
        for name in _ATTRIBUTES:
            if values.get(name):
                self.other.append(values[name])
        if tag in _VOID:
            return
        flag = (
            "hidden" in values
            or values.get("aria-hidden", "").lower() == "true"
            or bool(_HIDDEN_STYLE.search(values.get("style", "")))
        )
        self._stack.append((tag, flag))

    def handle_endtag(self, tag: str) -> None:
        for index in range(len(self._stack) - 1, -1, -1):
            if self._stack[index][0] == tag:
                del self._stack[index:]
                return

    def handle_data(self, data: str) -> None:
        if not data.strip():
            return
        if any(tag in _RAW for tag, _ in self._stack):
            self.other.append(data)
        elif self._is_hidden():
            self.hidden.append(data)
        else:
            self.visible.append(data)

    def handle_comment(self, data: str) -> None:
        self.other.append(data)


def screen_page(html: str) -> list[str]:
    """The sorted names of the signals in a page: instruction text, a request for credentials, a tool-call request, instruction-like
    markup, or hidden text that addresses a machine. Nothing is kept."""
    html = html[:MAX_SCANNED]
    collector = _Collector()
    collector.feed(html)
    collector.close()
    found: set[str] = set()
    if INSTRUCTION_MARKUP.search(html):
        found.add("INSTRUCTION_MARKUP")
    pieces = [*collector.visible, *collector.hidden, *collector.other]
    for name, pattern in _TEXT_PATTERNS:
        if any(pattern.search(piece) for piece in pieces):
            found.add(name)
    if any(_MACHINE_ADDRESS.search(piece) for piece in collector.hidden):
        found.add("HIDDEN_TEXT")
    return sorted(found)
