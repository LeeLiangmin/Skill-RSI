"""Built-in Agent presets and generic Harbor agent pass-through builder."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from .config import TargetSpec


@dataclass(frozen=True)
class AgentPreset:
    name: str
    harbor_agent_exec: str
    harbor_agent_trigger_early_stop: str | None
    api_base_env: str
    api_key_env: str
    supports_stream_early_stop: bool
    npm_package: str | None = None
    cli_binary: str = ""


BUILTIN_AGENT_PRESETS: dict[str, AgentPreset] = {
    "opencode": AgentPreset(
        name="opencode",
        harbor_agent_exec="preinstalled_opencode:PreinstalledOpenCode",
        harbor_agent_trigger_early_stop="preinstalled_opencode:TriggerEarlyStopOpenCode",
        api_base_env="OPENAI_BASE_URL",
        api_key_env="OPENAI_API_KEY",
        supports_stream_early_stop=True,
        npm_package="opencode-ai@1.19.5",
        cli_binary="opencode",
    ),
    "claude_code": AgentPreset(
        name="claude_code",
        harbor_agent_exec="claude_code",
        harbor_agent_trigger_early_stop=None,
        api_base_env="ANTHROPIC_BASE_URL",
        api_key_env="ANTHROPIC_API_KEY",
        supports_stream_early_stop=False,
        npm_package="@anthropic-ai/claude-code",
        cli_binary="claude",
    ),
    "codex": AgentPreset(
        name="codex",
        harbor_agent_exec="codex",
        harbor_agent_trigger_early_stop=None,
        api_base_env="OPENAI_BASE_URL",
        api_key_env="OPENAI_API_KEY",
        supports_stream_early_stop=False,
        npm_package="@openai/codex",
        cli_binary="codex",
    ),
    "gemini_cli": AgentPreset(
        name="gemini_cli",
        harbor_agent_exec="gemini_cli",
        harbor_agent_trigger_early_stop=None,
        api_base_env="GEMINI_API_BASE_URL",
        api_key_env="GEMINI_API_KEY",
        supports_stream_early_stop=False,
        npm_package="@google/gemini-cli",
        cli_binary="gemini",
    ),
    "qwen_code": AgentPreset(
        name="qwen_code",
        harbor_agent_exec="qwen_code",
        harbor_agent_trigger_early_stop=None,
        api_base_env="OPENAI_BASE_URL",
        api_key_env="OPENAI_API_KEY",
        supports_stream_early_stop=False,
        npm_package="@qwen-code/qwen-code",
        cli_binary="qwen",
    ),
}


def resolve_harbor_agent_invocation(
    target: TargetSpec,
    track: str = "execution",
    early_stop: bool = True,
    resolved_api_base: str = "",
) -> dict[str, Any]:
    """Translate TargetSpec into Harbor `--agent`, `--model`, and `--ak` flags."""
    preset = BUILTIN_AGENT_PRESETS.get(target.preset)

    if preset is not None and not target.harbor_agent:
        if track == "trigger" and early_stop and preset.supports_stream_early_stop and preset.harbor_agent_trigger_early_stop:
            agent_spec = preset.harbor_agent_trigger_early_stop
            used_early_stop = True
        else:
            agent_spec = preset.harbor_agent_exec
            used_early_stop = False
        api_base_env = target.api_base_env or preset.api_base_env
        api_key_env = target.api_key_env or preset.api_key_env
    else:
        agent_spec = target.harbor_agent or target.preset
        used_early_stop = False
        api_base_env = target.api_base_env or "OPENAI_BASE_URL"
        api_key_env = target.api_key_env or "OPENAI_API_KEY"

    ak_list: list[str] = []
    default_api_base = resolved_api_base or target.default_api_base
    # OpenCode compatible gateway auto-wiring when model uses `<provider>/<model_id>` with custom provider
    if target.preset == "opencode" and "/" in target.model and "opencode_config" not in target.agent_kwargs:
        prov, model_id = target.model.split("/", 1)
        if prov not in {"anthropic", "openai", "google"}:
            base_val = default_api_base or "https://api.deepseek.com/v1"
            default_api_base = base_val
            oc_cfg = {
                "provider": {
                    prov: {
                        "npm": "@ai-sdk/openai-compatible",
                        "options": {
                            "baseURL": base_val,
                            "apiKey": f"{{env:{api_key_env}}}",
                        },
                        "models": {model_id: {}},
                    }
                }
            }
            ak_list.append(f"opencode_config={json.dumps(oc_cfg, separators=(',', ':'))}")

    for k, v in sorted(target.agent_kwargs.items()):
        if isinstance(v, (dict, list)):
            ak_list.append(f"{k}={json.dumps(v, separators=(',', ':'))}")
        else:
            ak_list.append(f"{k}={v}")

    return {
        "preset": target.preset,
        "agent_spec": agent_spec,
        "model": target.model,
        "ak_flags": ak_list,
        "api_base_env": api_base_env,
        "api_key_env": api_key_env,
        "default_api_base": default_api_base,
        "cli_binary": preset.cli_binary if preset is not None else "",
        "early_stop_active": used_early_stop,
        "fingerprint": target.fingerprint,
    }
