import json
import pathlib
import subprocess
import sys
import unittest

GUARD = pathlib.Path(__file__).resolve().parents[1] / "agent-model-guard.py"
UNREADABLE = "agent-model-guard: the hook input could not be read and it names a pinned agent.\n"


def blocked(name):
    return "agent-model-guard: spawn %s again without `model`; its definition sets the model.\n" % name


class AgentModelGuardTests(unittest.TestCase):
    def run_guard(self, text):
        result = subprocess.run([sys.executable, "-I", str(GUARD)], input=text,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.stdout, "")
        return result.returncode, result.stderr

    def agent(self, **tool_input):
        return self.run_guard(json.dumps({"tool_name": "Agent", "tool_input": tool_input}))

    # The hook treats any `model` value, even an empty one, as an override.
    def test_pinned_agent_with_model_is_blocked(self):
        for name in ("repo-reviewer", "plan-checker"):
            for model in ("opus", "sonnet", "claude-opus-5-6", ""):
                with self.subTest(name=name, model=model):
                    result = self.agent(subagent_type=name, model=model, prompt="x")
                    self.assertEqual(result, (2, blocked(name)))

    # A near-miss spelling must not be a way past the pin.
    def test_spelling_variants_are_blocked(self):
        cases = ((" repo-reviewer", "repo-reviewer"), ("Plan-Checker", "plan-checker"),
                 ("repo_reviewer", "repo-reviewer"), ("plan checker\n", "plan-checker"))
        for spelled, name in cases:
            with self.subTest(spelled=spelled):
                self.assertEqual(self.agent(subagent_type=spelled, model="opus"), (2, blocked(name)))

    # The spawn the hook asks for, with no model or a null one, must go through.
    def test_pinned_agent_without_model_is_allowed(self):
        for name in ("repo-reviewer", "plan-checker"):
            for extra in ({}, {"model": None}):
                with self.subTest(name=name, extra=extra):
                    self.assertEqual(self.agent(subagent_type=name, prompt="x", **extra), (0, ""))

    # Only the two pinned agents are judged, by agent name and not by prompt text.
    def test_other_agents_keep_their_model(self):
        for tool_input in ({"subagent_type": "general-purpose", "model": "sonnet"},
                           {"subagent_type": "x:repo-reviewer", "model": "opus"},
                           {"model": "sonnet", "prompt": "repo-reviewer"}):
            with self.subTest(tool_input=tool_input):
                self.assertEqual(self.agent(**tool_input), (0, ""))

    # Input the hook cannot read is blocked only when it names a pinned agent.
    def test_unreadable_input(self):
        self.assertEqual(self.run_guard("{"), (0, ""))
        self.assertEqual(self.run_guard('{"subagent_type": "plan-checker"'), (2, UNREADABLE))
        listed = {"tool_name": "Agent", "tool_input": {"subagent_type": ["plan-checker"], "model": "opus"}}
        self.assertEqual(self.run_guard(json.dumps(listed)), (2, UNREADABLE))


if __name__ == "__main__":
    unittest.main()
