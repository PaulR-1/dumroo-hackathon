"""One tiny real Claude call: Claude Code sign-in, no built-in tools, JSON back."""
import json
import os
import sys
import time

import anyio

if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
    sys.exit("STOP: an API key or token is set, so this could bill it instead of the plan.")

# Drop settings inherited from a surrounding Claude Code session, so this
# behaves the same as it would in a normal terminal.
for name in list(os.environ):
    if name.startswith(("CLAUDE", "ANTHROPIC")):
        del os.environ[name]

from claude_agent_sdk import (  # noqa: E402
    AssistantMessage, ClaudeAgentOptions, ResultMessage, SystemMessage, query)

SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string"}, "reason": {"type": "string"}},
    "required": ["answer", "reason"],
    "additionalProperties": False,
}


async def main():
    options = ClaudeAgentOptions(
        model=sys.argv[1] if len(sys.argv) > 1 else "haiku",
        system_prompt="You solve fractions. Reply in the required JSON format.",
        tools=[],                # no built-in tools
        setting_sources=[],      # ignore this computer's Claude Code settings
        strict_mcp_config=True,  # no outside connectors
        max_turns=3,
        output_format={"type": "json_schema", "schema": SCHEMA},
    )
    start = time.time()
    result = None
    async for message in query(prompt="What is 1/2 + 1/3? Give the reason in one sentence.", options=options):
        if isinstance(message, SystemMessage) and message.subtype == "init":
            print("tools:", message.data.get("tools"), "| outside servers:", message.data.get("mcp_servers"))
            print("key source:", message.data.get("apiKeySource"), "| model:", message.data.get("model"))
        elif isinstance(message, AssistantMessage) and message.error:
            print("assistant error:", message.error)
        elif isinstance(message, ResultMessage):
            result = message
    if result is None or result.is_error:
        sys.exit(f"FAILED: {result}")
    data = result.structured_output
    assert set(data) == {"answer", "reason"}, data
    print("JSON:", json.dumps(data))
    print(f"turns: {result.num_turns} | seconds: {time.time() - start:.1f}")
    assert data["answer"].strip() == "5/6", data
    print("PASS")


anyio.run(main)
