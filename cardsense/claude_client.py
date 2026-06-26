import os
import yaml
import anthropic
from pathlib import Path


def load_config():
    config_path = Path.home() / "CardSense" / "config.yaml"
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def get_client():
    config = load_config()
    api_key = config.get("anthropic_api_key", "")
    if not api_key:
        raise ValueError(
            "No API key found. Open ~/CardSense/config.yaml and paste your key."
        )
    return anthropic.Anthropic(api_key=api_key)


def ask_claude(prompt: str, system: str = "", max_tokens: int = 4096) -> str:
    config = load_config()
    client = get_client()
    model = config.get("model", "claude-sonnet-4-6")

    messages = [{"role": "user", "content": prompt}]

    kwargs = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": messages,
    }
    if system:
        kwargs["system"] = system

    response = client.messages.create(**kwargs)
    return response.content[0].text