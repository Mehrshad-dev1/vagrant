import time
from dataclasses import dataclass

from openai import OpenAI
from backend.config import API_KEY, BASE_URL, MODEL


client = OpenAI(api_key=API_KEY, base_url=BASE_URL)


@dataclass
class Stats:
    """Cost of one run: how many calls, how many tokens, how long."""
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    seconds: float = 0.0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    def __str__(self) -> str:
        return (f"calls={self.calls} tokens={self.total_tokens} "
                f"(in={self.input_tokens}, out={self.output_tokens}) "
                f"time={self.seconds:.1f}s")


def excalid_chat(messages: list[dict],
         temperature: float = 0.2,
         response_format: dict | None = None,
         stats: Stats | None = None,
         model: str = MODEL) -> str:
    """One model call. Every call goes through here so cost can be counted."""
    kwargs = {"model": model, "messages": messages, "temperature": temperature}
    if response_format:
        kwargs["response_format"] = response_format

    start = time.perf_counter()
    resp = client.chat.completions.create(**kwargs)
    elapsed = time.perf_counter() - start

    if stats is not None:
        stats.calls += 1
        stats.seconds += elapsed
        if resp.usage: #some models don't return usage info
            stats.input_tokens += resp.usage.prompt_tokens or 0
            stats.output_tokens += resp.usage.completion_tokens or 0

    return (resp.choices[0].message.content or "").strip()