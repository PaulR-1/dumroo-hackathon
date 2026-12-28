"""Checks claude.py. Run: .venv\\Scripts\\python.exe -m checks.check_claude
Haiku only. One real answered call, and one small call that is cancelled."""
import asyncio
import json
import os
import secrets
import subprocess
import time

import claude
from claude_agent_sdk import tool

# No one presses Setup in a check, so this process counts it as done. check_setup.py tests Setup.
claude.ready = True

SCHEMA = {"type": "object", "properties": {"code": {"type": "string"}},
          "required": ["code"], "additionalProperties": False}
SYSTEM = "Use the get_code tool, then reply with the code it gives you, in the JSON format."
PROMPT = "What is today's secret code?"


def my_children():
    """(pid, name) of every process started by this Python program, however deep."""
    if os.name == "nt":
        command = ["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process | "
                   "ForEach-Object { '{0} {1} {2}' -f $_.ProcessId, $_.ParentProcessId, $_.Name }"]
    else:
        command = ["ps", "-eo", "pid=,ppid=,comm="]
    lines = subprocess.run(command, capture_output=True, text=True, check=True).stdout.splitlines()
    rows = [line.split(None, 2) for line in lines if line.strip()]
    found, parents = set(), {str(os.getpid())}
    while parents:
        children = {(pid, name) for pid, parent, name in rows if parent in parents}
        parents = {pid for pid, _ in children - found}
        found |= children
    return found


def claude_processes(processes):
    return {(pid, name) for pid, name in processes if "claude" in name.lower()}


async def check_real_tool_call():
    secret = "CODE-" + secrets.token_hex(4)
    ran = []

    @tool("get_code", "Returns today's secret code.", {})
    async def get_code(args):
        ran.append(True)
        return {"content": [{"type": "text", "text": secret}]}

    # Wrap the safety check so we can also print what Claude reported.
    real_check = claude._check_init
    seen = {}

    def spy(data, allowed):
        seen.update(data)
        real_check(data, allowed)

    claude._check_init = spy
    attempts = []
    start = time.time()
    try:
        answer = await claude.ask(PROMPT, SYSTEM, SCHEMA, "haiku", tools=[get_code],
                                  on_attempt=lambda: attempts.append(1))
    finally:
        claude._check_init = real_check
        if seen:
            print("   Claude reported tools:", seen.get("tools"), "| servers:", seen.get("mcp_servers"))
            print("   model:", seen.get("model"), "| key source:", seen.get("apiKeySource"))
    assert ran, "our Python function never ran"
    assert answer["code"] == secret, answer
    assert set(seen["tools"]) == {"mcp__dumroo__get_code", "StructuredOutput"}, seen["tools"]
    print(f"1. real call used our tool, JSON {json.dumps(answer)}, login: {claude.login_type()}, "
          f"attempts: {len(attempts)}, {time.time() - start:.1f} s")


async def check_timeout():
    attempts = []
    start = time.time()
    try:
        await claude.ask("Hi", "Reply.", SCHEMA, "haiku", timeout=0.2, retries=2,
                         on_attempt=lambda: attempts.append(1))
        raise AssertionError("should have timed out")
    except claude.ClaudeFailed as error:
        reason = str(error)
    seconds = time.time() - start
    assert len(attempts) == 3, attempts
    left = claude_processes(my_children())
    assert not left, left
    print(f"2. timeout: {len(attempts)} attempts, then ClaudeFailed '{reason}', "
          f"nothing left running, {seconds:.1f} s")


async def check_cancel():
    in_tool = asyncio.Event()

    @tool("get_code", "Returns today's secret code.", {})
    async def get_code(args):
        in_tool.set()          # Claude is now in the middle of the call
        await asyncio.sleep(60)

    attempts = []
    start = time.time()
    call = asyncio.create_task(claude.ask(PROMPT, SYSTEM, SCHEMA, "haiku", tools=[get_code],
                                          on_attempt=lambda: attempts.append(1)))
    waiting = asyncio.create_task(in_tool.wait())
    await asyncio.wait({call, waiting}, timeout=90, return_when=asyncio.FIRST_COMPLETED)
    if not in_tool.is_set():
        waiting.cancel()
        call.cancel()
        raise AssertionError(f"never got mid-call: {call.exception() if call.done() else 'slow'}")
    during = claude_processes(await asyncio.to_thread(my_children))
    assert during, "found no claude process during the call, so this check proves nothing"
    cancel_time = time.time()
    call.cancel()
    try:
        await call
        raise AssertionError("cancel was ignored")
    except asyncio.CancelledError:
        pass
    closed = time.time() - cancel_time
    await asyncio.sleep(1)
    left = during & my_children()
    # A killed parent would hide its children from the tree, so look by pid too.
    assert not left and not claude_processes(my_children()), left
    for pid, name in during:
        assert not still_running(pid, name), (pid, name)
    assert len(attempts) == 1, attempts
    print(f"3. cancel mid-call: CancelledError, {len(attempts)} attempt, {len(during)} claude "
          f"process(es) before, 0 after, closed in {closed:.1f} s, total {time.time() - start:.1f} s")


def still_running(pid, name):
    if os.name == "nt":
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True)
        return name.lower() in out.stdout.lower()
    return subprocess.run(["ps", "-p", pid], capture_output=True).returncode == 0


async def check_should_stop():
    attempts = []
    start = time.time()
    try:
        await claude.ask("Hi", "Reply.", SCHEMA, "haiku", should_stop=lambda: True,
                         on_attempt=lambda: attempts.append(1))
        raise AssertionError("should have raised Stopped")
    except claude.Stopped:
        pass
    assert not attempts, attempts
    print(f"4. should_stop: 0 attempts, Stopped, {time.time() - start:.1f} s")


async def main():
    # The free checks first, so a broken one fails before any plan usage.
    await check_should_stop()
    await check_timeout()
    await check_real_tool_call()
    await check_cancel()
    print("PASS")


asyncio.run(main())
