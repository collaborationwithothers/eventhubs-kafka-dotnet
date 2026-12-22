#!/usr/bin/env python3
"""Block an Agent call that would override a pinned reviewer model.

Claude Code (.claude/settings.json) calls this script as a PreToolUse hook on the
Agent tool, the tool that starts a subagent. A model passed with the call takes the
place of the `model` line in the agent's definition under .claude/agents/.

Exit 0 allows the call. Exit 2 blocks it, with the reason on stderr.
The script writes no file and makes no network call.

Plan: issue #978, items/978/plan-prompt-changes.md, contract C3.
"""
import json
import re
import sys

# The agents whose definitions set `model`. Add a name here when another agent is pinned.
PINNED_AGENTS = ("repo-reviewer", "plan-checker")


def normalise(name):
    """Ignore case, spacing and punctuation in an agent name.

    The colon is kept: it marks a plugin's own agent, which has its own definition.
    """
    return re.sub(r"[^a-z0-9:]", "", name.casefold())


def block(reason):
    print("agent-model-guard: " + reason, file=sys.stderr)
    return 2


def main():
    raw = sys.stdin.buffer.read().decode("utf-8", "replace")
    try:
        call = json.loads(raw)
        tool, tool_input = call["tool_name"], call["tool_input"]
        agent, model = tool_input.get("subagent_type"), tool_input.get("model")
        if agent is not None and agent != "" and not isinstance(agent, str):
            raise TypeError("subagent_type is not a string")
    except (ValueError, KeyError, TypeError, AttributeError):
        # Unreadable input is allowed unless it names a pinned agent.
        if any(name in raw for name in PINNED_AGENTS):
            return block("the hook input could not be read and it names a pinned agent.")
        return 0
    if tool != "Agent" or model is None or not agent:
        return 0
    for name in PINNED_AGENTS:
        if normalise(agent) == normalise(name):
            return block("spawn %s again without `model`; its definition sets the model." % name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
