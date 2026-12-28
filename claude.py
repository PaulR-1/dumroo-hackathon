"""The one place that calls Claude: no built-in tools, only ours, JSON back."""
import asyncio
import json
import os
import shutil
import subprocess
import tempfile
import threading
from concurrent.futures import Future
from contextlib import aclosing
from pathlib import Path

# A surrounding app can leak its own Claude settings into this program. Drop them
# all before loading the SDK, but keep a judge's own API key.
for name in list(os.environ):
    if name.upper().startswith(("CLAUDE", "ANTHROPIC")) and name.upper() != "ANTHROPIC_API_KEY":
        del os.environ[name]

import claude_agent_sdk  # noqa: E402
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
ready = False  # Setup is finished. Only a passed test call (try_account) sets it.
_test = None  # the test call now running, so two presses make one call
_early = None  # the look for an account that began when the program started
PROJECT = Path(__file__).resolve().parent
PLANS = ("team", "pro", "max", "enterprise", "free")  # the only plan names the page may show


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
    if not ready:  # first of all, so no call of any kind happens before Setup
        raise ClaudeFailed("Setup is not finished yet")
    return await _ask(prompt, system, schema, model, tools, timeout, retries, on_attempt,
                      should_stop, check)


async def _ask(prompt, system, schema, model, tools=(), timeout=120, retries=2,
               on_attempt=None, should_stop=None, check=None):
    """The call itself. Only ask() and the Setup test call below use it."""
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


# ---- Setup: which account is on this computer, and one small call to prove it works ----

def _program():
    """Claude Code itself: the copy that comes with the SDK, or the one on the PATH, as the SDK
    picks it. None if there is neither."""
    name = "claude.exe" if os.name == "nt" else "claude"
    bundled = Path(claude_agent_sdk.__file__).parent / "_bundled" / name
    return str(bundled) if bundled.is_file() else shutil.which(name)


def _login_command(program):
    """What a person types in a terminal in the project folder. It must not show their name."""
    try:
        path = os.path.relpath(program, PROJECT)
    except ValueError:  # another drive
        path = ""
    # A space would need quotes, which PowerShell and cmd read differently.
    if not path or " " in path or Path.home().name.lower() in path.lower():
        path = "claude"
    return f"{path} auth login"


def _account(found, plan=None, command=""):
    return {"found": found, "plan": plan, "command": command}


def look_early():
    """Start looking in the background: on a busy computer Claude Code can take 15 seconds."""
    global _early
    _early = Future()
    threading.Thread(target=lambda answer: answer.set_result(_look()), args=(_early,),
                     daemon=True).start()


def find_account():
    """The answer of the early look, once. After that ("Check again") it looks afresh."""
    global _early
    early, _early = _early, None
    return early.result() if early else _look()


def _look():
    """found is "key", "account", "none" (not signed in), "slow" (no answer in time) or "missing"
    (no usable Claude Code). It reads no file and starts no sign-in."""
    if os.environ.get("ANTHROPIC_API_KEY"):  # the key wins in real calls
        return _account("key")
    program = _program()
    if program is None:
        return _account("missing")
    try:
        run = subprocess.run([program, "auth", "status"], cwd=EMPTY_FOLDER.name, timeout=60,
                             stdin=subprocess.DEVNULL, capture_output=True,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        status = json.loads(run.stdout)
        # The answer also holds the email, organisation and folders. Take two fields only.
        signed_in, plan, code = status.get("loggedIn"), status.get("subscriptionType"), run.returncode
        del run, status
    except subprocess.TimeoutExpired:
        return _account("slow")
    except Exception:  # never pass the error on: it can quote the answer
        return _account("missing")
    if signed_in is True and code == 0:
        return _account("account", plan.capitalize() if plan in PLANS else None)
    if signed_in is False:
        return _account("none", command=_login_command(program))
    return _account("missing")


async def _test_call():
    """The one call made before Setup is finished. None if it worked, else what to tell them."""
    global ready
    schema = {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"],
              "additionalProperties": False}
    try:
        await _ask("Answer with ok set to true.", "This is a connection test.", schema, "haiku",
                   timeout=20, retries=1)  # Claude sometimes never answers; the second try does
    except ClaudeFailed as error:
        why = str(error)
        if "usage limit" in why or "429" in why:
            next_step = "Wait until the limit resets, then try again."
        elif any(word in why for word in ("sign-in", "401", "403")):
            next_step = "Sign in to Claude again, or check your API key, then try again."
        else:
            next_step = "Check the internet connection, then try again."
        return f"The test call did not work: {why}. {next_step}"
    ready = True
    return None


async def try_account():
    """Make the test call, unless one already passed. None if Setup is finished."""
    global _test
    if ready:
        return None
    if _test is None or _test.done():  # a second press waits for the first one's call
        _test = asyncio.create_task(_test_call())
    return await asyncio.shield(_test)
