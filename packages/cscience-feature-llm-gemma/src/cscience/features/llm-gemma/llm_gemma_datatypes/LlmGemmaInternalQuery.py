from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LlmGemmaInference:
    system_prompt: str
    user_prompt: str
    context: str

