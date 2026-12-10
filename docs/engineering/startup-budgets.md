# Startup read budgets

The JSON block below lists, for each session role and tool, the files that role loads or is told to read before it starts work, and the byte budget of each role-and-tool cell. `.NET verification` fails when a cell's budget differs from the value `scripts/startup-bytes.py` measures, in either direction. A pull request that changes a counted file sets the affected budgets in this block to the values `measure` reports.

How the check works, and what `loading` and `basis` mean: [Documentation checks, "Startup read budgets"](documentation-checks.md#startup-read-budgets).

```json
{
  "version": 1,
  "roles": [
    "planning",
    "plan-check",
    "implementation",
    "cold-review",
    "control-session"
  ],
  "tools": [
    "claude-code",
    "codex",
    "antigravity"
  ],
  "skills": {
    "planning": ".agents/skills/plan-pr/SKILL.md",
    "plan-check": ".agents/skills/plan-check/SKILL.md",
    "implementation": ".agents/skills/implement-plan/SKILL.md",
    "cold-review": ".agents/skills/repo-review/SKILL.md",
    "control-session": ".agents/skills/control-session/SKILL.md"
  },
  "cells": {
    "planning": {
      "claude-code": {
        "reads": [
          {
            "path": "CLAUDE.md",
            "loading": "verified",
            "basis": "Loaded at launch with its @AGENTS.md import (code.claude.com/docs/en/memory, read 2026-12-10)"
          },
          {
            "path": "AGENTS.md",
            "loading": "verified",
            "basis": "Loaded at launch with its @AGENTS.md import (code.claude.com/docs/en/memory, read 2026-12-10)"
          },
          {
            "path": "docs/agents/factory.md",
            "loading": "verified",
            "basis": "Whole file: verified for Claude Code's Read tool for files under 2,000 lines (#826 decision 7580792334 point 2) and 25,000 tokens (code.claude.com/docs/en/tools-reference, read 2026-12-10)"
          },
          {
            "path": "docs/agents/factory-planning.md",
            "loading": "verified",
            "basis": "Whole file: verified for Claude Code's Read tool for files under 2,000 lines (#826 decision 7580792334 point 2) and 25,000 tokens (code.claude.com/docs/en/tools-reference, read 2026-12-10)"
          },
          {
            "path": "docs/agents/pull-requests.md",
            "loading": "verified",
            "basis": "Whole file: verified for Claude Code's Read tool for files under 2,000 lines (#826 decision 7580792334 point 2) and 25,000 tokens (code.claude.com/docs/en/tools-reference, read 2026-12-10)"
          },
          {
            "path": ".agents/skills/plan-pr/SKILL.md",
            "loading": "verified",
            "basis": "SKILL.md content enters the conversation when invoked (code.claude.com/docs/en/skills, read 2026-12-10)"
          }
        ],
        "budget": 114070
      },
      "codex": {
        "reads": [
          {
            "path": "AGENTS.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/factory.md",
            "loading": "assumption",
            "basis": "Partial read reported by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/factory-planning.md",
            "loading": "assumption",
            "basis": "Partial read reported by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/pull-requests.md",
            "loading": "assumption",
            "basis": "Partial read reported by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": ".agents/skills/plan-pr/SKILL.md",
            "loading": "assumption",
            "basis": "Codex loads the full SKILL.md when the skill is used (learn.chatgpt.com/docs/build-skills, read 2026-12-10, from a page summary); assumption until the #826 decision 7580792334 point 8 probe"
          }
        ],
        "budget": 105618
      },
      "antigravity": {
        "reads": [
          {
            "path": "AGENTS.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/antigravity.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/factory.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/factory-planning.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/pull-requests.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": ".agents/skills/plan-pr/SKILL.md",
            "loading": "assumption",
            "basis": "Whole file: assumption until the #826 decision 7580792334 point 8 probe"
          }
        ],
        "budget": 110166
      }
    },
    "plan-check": {
      "claude-code": {
        "reads": [
          {
            "path": "CLAUDE.md",
            "loading": "verified",
            "basis": "Subagents receive CLAUDE.md and its import unless omitClaudeMd is set (code.claude.com/docs/en/sub-agents, read 2026-12-10)"
          },
          {
            "path": "AGENTS.md",
            "loading": "verified",
            "basis": "Subagents receive CLAUDE.md and its import unless omitClaudeMd is set (code.claude.com/docs/en/sub-agents, read 2026-12-10)"
          },
          {
            "path": ".claude/agents/plan-checker.md",
            "loading": "verified",
            "basis": "Subagent definition counted whole (#826 decision 7580792334 point 4)"
          },
          {
            "path": "docs/agents/factory.md",
            "loading": "verified",
            "basis": "Whole file: verified for Claude Code's Read tool for files under 2,000 lines (#826 decision 7580792334 point 2) and 25,000 tokens (code.claude.com/docs/en/tools-reference, read 2026-12-10)"
          },
          {
            "path": "docs/agents/factory-planning.md",
            "loading": "verified",
            "basis": "Whole file: verified for Claude Code's Read tool for files under 2,000 lines (#826 decision 7580792334 point 2) and 25,000 tokens (code.claude.com/docs/en/tools-reference, read 2026-12-10)"
          },
          {
            "path": "docs/agents/pull-requests.md",
            "loading": "verified",
            "basis": "Whole file: verified for Claude Code's Read tool for files under 2,000 lines (#826 decision 7580792334 point 2) and 25,000 tokens (code.claude.com/docs/en/tools-reference, read 2026-12-10)"
          },
          {
            "path": ".agents/skills/plan-check/SKILL.md",
            "loading": "verified",
            "basis": "Whole file: verified for Claude Code's Read tool for files under 2,000 lines (#826 decision 7580792334 point 2) and 25,000 tokens (code.claude.com/docs/en/tools-reference, read 2026-12-10)"
          }
        ],
        "budget": 111770
      },
      "codex": {
        "reads": [
          {
            "path": "AGENTS.md",
            "loading": "assumption",
            "basis": "Whole file: assumption until the #826 decision 7580792334 point 8 probe"
          },
          {
            "path": ".codex/agents/plan-checker.toml",
            "loading": "assumption",
            "basis": "Whole file: assumption until the #826 decision 7580792334 point 8 probe"
          },
          {
            "path": "docs/agents/factory.md",
            "loading": "assumption",
            "basis": "Partial read reported by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/factory-planning.md",
            "loading": "assumption",
            "basis": "Partial read reported by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/pull-requests.md",
            "loading": "assumption",
            "basis": "Partial read reported by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": ".agents/skills/plan-check/SKILL.md",
            "loading": "assumption",
            "basis": "Codex loads the full SKILL.md when the skill is used (learn.chatgpt.com/docs/build-skills, read 2026-12-10, from a page summary); assumption until the #826 decision 7580792334 point 8 probe"
          }
        ],
        "budget": 103745
      },
      "antigravity": {
        "reads": [
          {
            "path": "AGENTS.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/factory.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/factory-planning.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/pull-requests.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": ".agents/skills/plan-check/SKILL.md",
            "loading": "assumption",
            "basis": "Whole file: assumption until the #826 decision 7580792334 point 8 probe"
          }
        ],
        "budget": 102546
      }
    },
    "implementation": {
      "claude-code": {
        "reads": [
          {
            "path": "CLAUDE.md",
            "loading": "verified",
            "basis": "Loaded at launch with its @AGENTS.md import (code.claude.com/docs/en/memory, read 2026-12-10)"
          },
          {
            "path": "AGENTS.md",
            "loading": "verified",
            "basis": "Loaded at launch with its @AGENTS.md import (code.claude.com/docs/en/memory, read 2026-12-10)"
          },
          {
            "path": "docs/agents/factory.md",
            "loading": "verified",
            "basis": "Whole file: verified for Claude Code's Read tool for files under 2,000 lines (#826 decision 7580792334 point 2) and 25,000 tokens (code.claude.com/docs/en/tools-reference, read 2026-12-10)"
          },
          {
            "path": "docs/agents/factory-implementation.md",
            "loading": "verified",
            "basis": "Whole file: verified for Claude Code's Read tool for files under 2,000 lines (#826 decision 7580792334 point 2) and 25,000 tokens (code.claude.com/docs/en/tools-reference, read 2026-12-10)"
          },
          {
            "path": "docs/agents/pull-requests.md",
            "loading": "verified",
            "basis": "Whole file: verified for Claude Code's Read tool for files under 2,000 lines (#826 decision 7580792334 point 2) and 25,000 tokens (code.claude.com/docs/en/tools-reference, read 2026-12-10)"
          },
          {
            "path": ".agents/skills/implement-plan/SKILL.md",
            "loading": "verified",
            "basis": "SKILL.md content enters the conversation when invoked (code.claude.com/docs/en/skills, read 2026-12-10)"
          }
        ],
        "budget": 108868
      },
      "codex": {
        "reads": [
          {
            "path": "AGENTS.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/factory.md",
            "loading": "assumption",
            "basis": "Partial read reported by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/factory-implementation.md",
            "loading": "assumption",
            "basis": "Partial read reported by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/pull-requests.md",
            "loading": "assumption",
            "basis": "Partial read reported by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": ".agents/skills/implement-plan/SKILL.md",
            "loading": "assumption",
            "basis": "Codex loads the full SKILL.md when the skill is used (learn.chatgpt.com/docs/build-skills, read 2026-12-10, from a page summary); assumption until the #826 decision 7580792334 point 8 probe"
          }
        ],
        "budget": 100416
      },
      "antigravity": {
        "reads": [
          {
            "path": "AGENTS.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/antigravity.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/factory.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/factory-implementation.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/pull-requests.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": ".agents/skills/implement-plan/SKILL.md",
            "loading": "assumption",
            "basis": "Whole file: assumption until the #826 decision 7580792334 point 8 probe"
          }
        ],
        "budget": 104964
      }
    },
    "cold-review": {
      "claude-code": {
        "reads": [
          {
            "path": "AGENTS.md",
            "loading": "verified",
            "basis": "Whole file: verified for Claude Code's Read tool for files under 2,000 lines (#826 decision 7580792334 point 2) and 25,000 tokens (code.claude.com/docs/en/tools-reference, read 2026-12-10)"
          },
          {
            "path": ".claude/agents/repo-reviewer.md",
            "loading": "verified",
            "basis": "Subagent definition counted whole (#826 decision 7580792334 point 4)"
          },
          {
            "path": "docs/agents/pull-requests.md",
            "loading": "verified",
            "basis": "Whole file: verified for Claude Code's Read tool for files under 2,000 lines (#826 decision 7580792334 point 2) and 25,000 tokens (code.claude.com/docs/en/tools-reference, read 2026-12-10)"
          },
          {
            "path": ".agents/skills/repo-review/SKILL.md",
            "loading": "verified",
            "basis": "Whole file: verified for Claude Code's Read tool for files under 2,000 lines (#826 decision 7580792334 point 2) and 25,000 tokens (code.claude.com/docs/en/tools-reference, read 2026-12-10)"
          }
        ],
        "budget": 53542
      },
      "codex": {
        "reads": [
          {
            "path": "AGENTS.md",
            "loading": "assumption",
            "basis": "Whole file: assumption until the #826 decision 7580792334 point 8 probe"
          },
          {
            "path": "docs/agents/pull-requests.md",
            "loading": "assumption",
            "basis": "Partial read reported by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": ".agents/skills/repo-review/SKILL.md",
            "loading": "assumption",
            "basis": "Codex loads the full SKILL.md when the skill is used (learn.chatgpt.com/docs/build-skills, read 2026-12-10, from a page summary); assumption until the #826 decision 7580792334 point 8 probe"
          }
        ],
        "budget": 52736
      },
      "antigravity": {
        "reads": [
          {
            "path": "AGENTS.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/pull-requests.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": ".agents/skills/repo-review/SKILL.md",
            "loading": "assumption",
            "basis": "Whole file: assumption until the #826 decision 7580792334 point 8 probe"
          }
        ],
        "budget": 52736
      }
    },
    "control-session": {
      "claude-code": {
        "reads": [
          {
            "path": "CLAUDE.md",
            "loading": "verified",
            "basis": "Loaded at launch with its @AGENTS.md import (code.claude.com/docs/en/memory, read 2026-12-10)"
          },
          {
            "path": "AGENTS.md",
            "loading": "verified",
            "basis": "Loaded at launch with its @AGENTS.md import (code.claude.com/docs/en/memory, read 2026-12-10)"
          },
          {
            "path": "docs/agents/factory.md",
            "loading": "verified",
            "basis": "Whole file: verified for Claude Code's Read tool for files under 2,000 lines (#826 decision 7580792334 point 2) and 25,000 tokens (code.claude.com/docs/en/tools-reference, read 2026-12-10)"
          },
          {
            "path": "docs/agents/factory-control.md",
            "loading": "verified",
            "basis": "Whole file: verified for Claude Code's Read tool for files under 2,000 lines (#826 decision 7580792334 point 2) and 25,000 tokens (code.claude.com/docs/en/tools-reference, read 2026-12-10)"
          },
          {
            "path": "docs/agents/pull-requests.md",
            "loading": "verified",
            "basis": "Whole file: verified for Claude Code's Read tool for files under 2,000 lines (#826 decision 7580792334 point 2) and 25,000 tokens (code.claude.com/docs/en/tools-reference, read 2026-12-10)"
          },
          {
            "path": ".agents/skills/control-session/SKILL.md",
            "loading": "verified",
            "basis": "SKILL.md content enters the conversation when invoked (code.claude.com/docs/en/skills, read 2026-12-10)"
          }
        ],
        "budget": 109143
      },
      "codex": {
        "reads": [
          {
            "path": "AGENTS.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/factory.md",
            "loading": "assumption",
            "basis": "Partial read reported by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/factory-control.md",
            "loading": "assumption",
            "basis": "Partial read reported by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/pull-requests.md",
            "loading": "assumption",
            "basis": "Partial read reported by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": ".agents/skills/control-session/SKILL.md",
            "loading": "assumption",
            "basis": "Codex loads the full SKILL.md when the skill is used (learn.chatgpt.com/docs/build-skills, read 2026-12-10, from a page summary); assumption until the #826 decision 7580792334 point 8 probe"
          }
        ],
        "budget": 100691
      },
      "antigravity": {
        "reads": [
          {
            "path": "AGENTS.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/antigravity.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/factory.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/factory-control.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": "docs/agents/pull-requests.md",
            "loading": "verified",
            "basis": "Verified by the #826 decision 7580792334 point 8 probe on 2026-12-10 (pull request record)"
          },
          {
            "path": ".agents/skills/control-session/SKILL.md",
            "loading": "assumption",
            "basis": "Whole file: assumption until the #826 decision 7580792334 point 8 probe"
          }
        ],
        "budget": 105239
      }
    }
  }
}
```
