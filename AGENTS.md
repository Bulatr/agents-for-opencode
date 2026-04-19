# AGENTS.md

## Overview

This is a **configuration workspace** for an autonomous multi-agent AI development system on Python. It defines agent prompts, orchestration logic, and OpenCode/LM Studio integration.

## Tech Stack

- **LLM**: Local via LM Studio at `192.168.0.110:1234/v1` (qwen/qwen3.6-35b-a3b or qwen/qwen3.5-9b)
- **MCP**: TestSprite enabled with API key configured in `opencode.json`
- **Optional**: LM Studio API key in `.env` (AUTO_AGENT_LM_STUDIO_API_KEY)

## Agent Pipeline (Orchestrator)

```
architect → planner → developer → reviewer → writer → devops
```

- 8 defined agents: architect, planner, developer, reviewer, devops, ai-product, writer, orchestrator
- Orchestrator manages the full pipeline
- Constraints: `max_steps: 25`, `budget: 25000.0`

## Key Commands

This is a config-only repo — no build/test commands. The system runs via OpenCode which orchestrates the agents defined in `main-prompt.md` and `Multi-Agent.md`.

## Files

| File | Purpose |
|------|---------|
| `opencode.json` | OpenCode config (provider, MCP, models) |
| `main-prompt.md` | System architecture & constraints |
| `Multi-Agent.md` | Agent definitions & orchestration rules |
| `.env` | Local API keys (LM Studio) |

## Notes

- Agents follow strict pipeline — do not skip steps unless task is trivial
- Orchestrator must log actions and update memory after each step
- Auto-apply mode: changes applied automatically, diff preserved, rollback on error