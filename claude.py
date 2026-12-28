"""The one place that calls Claude: no built-in tools, only ours, JSON back."""
import asyncio
import os
import tempfile
from contextlib import aclosing

# A surrounding app can leak its own Claude settings into this program. Drop them
# all before loading the SDK, but keep a judge's own API key.
for name in list(os.environ):
    if name.upper().startswith(("CLAUDE", "ANTHROPIC")) and name.upper() != "ANTHROPIC_API_KEY":
        del os.environ[name]

import jsonschema  # noqa: E402
from claude_agent_sdk import (  # noqa: E402
    AssistantMessage, ClaudeAgentOptions, CLINotFoundError, ResultMessage,
    SystemMessage, create_sdk_mcp_server, query)

# Claude runs in an empty folder, so it never sees the project.
EMPTY_FOLDER = tempfile.TemporaryDirectory(prefix="dumroo-claude-", ignore_cleanup_errors=True)
PAUSE_SECONDS = 2
# Problems that trying again cannot fix. Retrying them would only waste plan limits.
NO_RETRY = {"authentication_failed": "the sign-in or API key was not accepted",
            "billing_error": "there is a billing problem on the account",
            "rate_limit": "the usage limit is reached",
            "invalid_request": "Claude rejected the request"}
NO_RETRY_STATUS = {400, 401, 402, 403, 404, 429}
_key_source = None  # what Claude last said it signed in with


class ClaudeFailed(Exception):
    """No answer. The message is a short reason that is safe to show the parent."""


class Stopped(Exception):
    """should_stop() said no more calls."""


def login_type():
    if _key_source is None:  # no call made yet
        return "API key" if os.environ.get("ANTHROPIC_API_KEY") else "Claude sign-in"
    return "Claude sign-in" if _key_source == "none" else "API key"


def _check_init(data, allowed):
    """Claude lists what it can use. Anything that is not ours ends the call."""
    global _key_source
    _key_source = data.get("apiKeySource", "none")
    extra_tools = set(data.get("tools", [])) - set(allowed) - {"StructuredOutput"}
    extra_servers = {s["name"] for s in data.get("mcp_servers", [])} - {"dumroo"}
    if extra_tools or extra_servers:
        raise ClaudeFailed(f"it had tools it should not have: {sorted(extra_tools | extra_servers)}")


async def _one_call(prompt, options):
    # aclosing: if we leave early, the Claude process is still shut down.
    async with aclosing(query(prompt=prompt, options=options)) as messages:
        async for message in messages:
            if isinstance(message, SystemMessage) and message.subtype == "init":
                _check_init(message.data, options.allowed_tools)
            elif isinstance(message, AssistantMessage) and message.error in NO_RETRY:
                raise ClaudeFailed(NO_RETRY[message.error])
            elif isinstance(message, ResultMessage):
                if message.api_error_status in NO_RETRY_STATUS:
                    raise ClaudeFailed(f"Claude refused the call (status {message.api_error_status})")
                if message.is_error:
                    raise RuntimeError(message.subtype)
                return message.structured_output
    raise RuntimeError("no result")


def _raise_if_cancelled():
    # STOP cancels this task. Never let a library error hide that and cause a retry.
    if asyncio.current_task().cancelling():
        raise asyncio.CancelledError


async def ask(prompt, system, schema, model, tools=(), timeout=120, retries=2,
              on_attempt=None, should_stop=None, check=None):
    """Return Claude's answer as a dict that matches schema. check(answer) may raise ValueError
    for what a schema can't say; that also means trying again."""
    options = ClaudeAgentOptions(
        model=model,
        system_prompt=system,
        tools=[],                # no built-in tools
        setting_sources=[],      # ignore this computer's Claude Code settings
        strict_mcp_config=True,  # no outside connectors
        mcp_servers={"dumroo": create_sdk_mcp_server("dumroo", tools=list(tools))} if tools else {},
        allowed_tools=[f"mcp__dumroo__{t.name}" for t in tools],
        max_turns=10,            # room for several tool uses, then the JSON answer
        output_format={"type": "json_schema", "schema": schema},
        cwd=EMPTY_FOLDER.name,
    )
    reason = ""
    for attempt in range(1 + retries):
        if should_stop and should_stop():
            raise Stopped("stopped before calling Claude")
        if on_attempt:
            on_attempt()
        try:
            # CancelledError is not an Exception, so it passes straight through.
            answer = await asyncio.wait_for(_one_call(prompt, options), timeout)
            _raise_if_cancelled()
            jsonschema.validate(answer, schema)
            if check:
                check(answer)
            return answer
        except ClaudeFailed:
            raise
        except CLINotFoundError:
            raise ClaudeFailed("Claude Code is not installed") from None
        except TimeoutError:
            reason = f"there was no answer within {timeout} seconds"
        except (jsonschema.ValidationError, ValueError):
            reason = "the answer was not in the required format"
        except Exception as error:  # network or process trouble
            reason = f"the connection to Claude failed ({type(error).__name__})"
        _raise_if_cancelled()
        if attempt < retries:
            await asyncio.sleep(PAUSE_SECONDS)
    raise ClaudeFailed(reason)
