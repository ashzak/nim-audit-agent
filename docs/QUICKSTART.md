# Quick Start Guide

Get up and running with nim-audit-agent in 5 minutes.

## Installation

```bash
pip install nim-audit-agent
```

Or from source:
```bash
git clone https://github.com/ashzak/nim-audit-agent.git
cd nim-audit-agent
pip install -e .
```

## Choose Your Interface

nim-audit-agent offers 4 ways to interact:

| Interface | Best For | Command |
|-----------|----------|---------|
| CLI | Quick queries | `nim-audit-agent ask "..."` |
| Chat | Interactive sessions | `nim-audit-agent chat` |
| Web UI | Visual interface | `nim-audit-server` + `cd ui && npm run dev` |
| MCP | Claude Desktop integration | Configure in claude_desktop_config.json |

## Basic Usage

### 1. Check GPU Compatibility

```bash
nim-audit-agent ask "Check A100 compatibility for nvcr.io/nim/meta/llama3:latest"
```

### 2. Compare Container Versions

```bash
nim-audit-agent ask "Compare nvcr.io/nim/meta/llama3:1.0 to nvcr.io/nim/meta/llama3:1.1"
```

### 3. Security Lint

```bash
nim-audit-agent ask "Lint nvcr.io/nim/meta/llama3:latest"
```

### 4. Run Tools Directly

```bash
# No AI needed - direct tool execution
nim-audit-agent run gpu_compat --image nvcr.io/nim/meta/llama3:latest --gpu A100
nim-audit-agent run env_describe --var NIM_MAX_BATCH_SIZE
```

## AI Provider Setup

### Option A: No AI (Fastest)

```bash
nim-audit-agent ask "..." --provider none
```
Returns template-based reports. Instant response.

### Option B: Ollama (Free, Local)

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Pull a model
ollama pull kimi-k2.5

# Use it
nim-audit-agent ask "..." --provider ollama
```

### Option C: Cloud Providers (Best Quality)

```bash
# Anthropic
export ANTHROPIC_API_KEY="your-key"
nim-audit-agent ask "..." --provider anthropic

# OpenAI
export OPENAI_API_KEY="your-key"
nim-audit-agent ask "..." --provider openai
```

## Understanding Results

### Risk Levels

| Level | Score | Action |
|-------|-------|--------|
| LOW | 0-25 | Safe to deploy |
| MEDIUM | 26-50 | Review before deploy |
| HIGH | 51-75 | Fix issues first |
| CRITICAL | 76-100 | Do not deploy |

### Sample Output

```
Risk Level: CRITICAL (Score: 81/100)

Key Findings:
[CRITICAL] Missing version label (nim-001)
[CRITICAL] Missing model name label (nim-003)
[HIGH] Container runs as root (nim-002)

Recommendations:
1. DO NOT deploy without addressing critical issues
2. Add required Docker labels
3. Configure non-root user
```

## Web UI

```bash
# Terminal 1: Start API
nim-audit-server

# Terminal 2: Start UI
cd ui && npm install && npm run dev
```

Open http://localhost:5173

## Next Steps

- [MCP Guide](MCP_GUIDE.md) - Integrate with Claude Desktop
- [API Reference](../README.md#api-reference) - REST API docs
- [Tool Reference](../README.md#available-tools) - All available tools
