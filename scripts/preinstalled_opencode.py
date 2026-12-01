"""Harbor OpenCode adapters that reuse the opencode CLI pre-baked in pilot images."""

from __future__ import annotations

import os
import shlex
from typing import TYPE_CHECKING, Any, override

from harbor.agents.installed.base import NonZeroAgentExitCodeError, with_prompt_template
from harbor.agents.installed.opencode import OpenCode
from harbor.models.agent.context import AgentContext

if TYPE_CHECKING:
    from harbor.environments.base import BaseEnvironment
    from harbor.models.trajectories import Trajectory

_CA_BUNDLE_PREDICATE = "[ -s /etc/ssl/certs/ca-certificates.crt ] || [ -s /etc/pki/tls/certs/ca-bundle.crt ]"
_MUSL_PREDICATE = "ldd --version 2>&1 | grep -qi musl || [ -f /etc/alpine-release ]"


class PreinstalledOpenCode(OpenCode):
    """Directly extend Harbor's OpenCode: skip redundant installs and preserve bash exit codes in ATIF."""

    def _convert_events_to_trajectory(self, events: list[dict[str, Any]]) -> Trajectory | None:
        normalized = []
        for event in events:
            part = event.get("part")
            if event.get("type") == "tool_use" and isinstance(part, dict) and part.get("tool") == "bash":
                state = part.get("state")
                if isinstance(state, dict) and state.get("status") in {"completed", "error"}:
                    metadata = state.get("metadata")
                    exit_code = metadata.get("exit") if isinstance(metadata, dict) else None
                    if type(exit_code) is int:
                        output = f"Exit code: {exit_code}\n{state.get('output') or ''}"
                        event = {**event, "part": {**part, "state": {**state, "output": output}}}
            normalized.append(event)
        return super()._convert_events_to_trajectory(normalized)

    async def ensure_system_dependencies(
        self,
        environment: BaseEnvironment,
        dependencies: tuple[str, ...],
    ) -> None:
        if {"nodejs", "npm"}.intersection(dependencies):
            probe = await environment.exec(
                command=(
                    f"if {_MUSL_PREDICATE}; then printf '%s' system; "
                    f"elif {_CA_BUNDLE_PREDICATE}; then printf '%s' bundled; "
                    "else printf '%s' bundled-without-ca; fi"
                ),
                user="root",
            )
            branch = (probe.stdout or "").strip()
            if probe.return_code == 0 and branch in {"bundled", "bundled-without-ca"}:
                bundled = tuple(d for d in dependencies if d not in {"nodejs", "npm"})
                dependencies = (*bundled, "ca_certificates") if branch == "bundled-without-ca" else bundled
        await super().ensure_system_dependencies(environment, dependencies)

    async def install(self, environment: BaseEnvironment) -> None:
        result = await self.exec_as_agent(
            environment,
            command="[ -f ~/.nvm/nvm.sh ] && . ~/.nvm/nvm.sh; opencode --version",
        )
        if result.return_code == 0 and (result.stdout or "").strip():
            return
        await super().install(environment)


_EARLY_STOP_RUNNER = r"""
import json, os, signal, subprocess, sys

out_path = sys.argv[1]
max_steps = int(sys.argv[2])
cmd = sys.argv[3:]

proc = subprocess.Popen(
    cmd,
    stdin=subprocess.DEVNULL,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1,
    start_new_session=True,
)

skill_seen = False
step_finishes = 0

def stop_proc():
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        proc.wait(timeout=3)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

with open(out_path, "w", encoding="utf-8", buffering=1) as fh:
    assert proc.stdout is not None
    for line in proc.stdout:
        fh.write(line)
        fh.flush()
        s = line.strip()
        if not s.startswith("{"):
            continue
        try:
            ev = json.loads(s)
        except Exception:
            continue
        etype = ev.get("type")
        if etype == "tool_use":
            part = ev.get("part") or {}
            tool = str(part.get("tool") or "").lower()
            if tool in {"skill", "load_skill", "use_skill"}:
                skill_seen = True
        elif etype == "step_finish":
            step_finishes += 1
            if skill_seen or (max_steps > 0 and step_finishes >= max_steps):
                stop_proc()
                break

proc.wait()
sys.exit(0)
"""


class TriggerEarlyStopOpenCode(PreinstalledOpenCode):
    """Stream-watch opencode JSON events and stop right after skill() or max_steps."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._trigger_max_steps = int(os.environ.get("PILOT_TRIGGER_MAX_STEPS", "6"))

    @override
    @with_prompt_template
    async def run(
        self,
        instruction: str,
        environment: BaseEnvironment,
        context: AgentContext,
    ) -> None:
        self._instruction = instruction
        if not self.model_name:
            raise ValueError("Model name must be in the format provider/model_name")

        env = dict(self.model_connection.env)
        env["OPENCODE_FAKE_VCS"] = "git"
        env["XDG_DATA_HOME"] = (
            self.environment_logs_dir / "opencode" / "xdg-data"
        ).as_posix()
        env["XDG_STATE_HOME"] = (
            self.environment_logs_dir / "opencode" / "xdg-state"
        ).as_posix()

        skills_command = self._build_register_skills_command()
        if skills_command:
            await self.exec_as_agent(environment, command=skills_command, env=env)

        mcp_command = self._build_register_config_command()
        if mcp_command:
            await self.exec_as_agent(environment, command=mcp_command, env=env)

        cli_flags = self.build_cli_flags()
        cli_flags_parts = shlex.split(cli_flags) if cli_flags else []
        opencode_args = [
            "opencode",
            f"--model={self._execution_model_name()}",
            "run",
            "--format=json",
            *(["--continue"] if self._resume else []),
            *cli_flags_parts,
            "--thinking",
            "--dangerously-skip-permissions",
            "--",
            instruction,
        ]
        out_path = (self.environment_logs_dir / self._OUTPUT_FILENAME).as_posix()
        quoted_cmd = " ".join(shlex.quote(a) for a in opencode_args)
        runner_code = shlex.quote(_EARLY_STOP_RUNNER)

        await self.exec_as_agent(
            environment,
            command=(
                "[ -f ~/.nvm/nvm.sh ] && . ~/.nvm/nvm.sh; "
                f"python3 -c {runner_code} {shlex.quote(out_path)} "
                f"{self._trigger_max_steps} {quoted_cmd}"
            ),
            env=env,
        )

        if messages := self._error_messages():
            raise NonZeroAgentExitCodeError(
                "OpenCode emitted error event(s): " + "; ".join(messages[:3])
            )
