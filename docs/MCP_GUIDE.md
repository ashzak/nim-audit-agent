# MCP Server Guide

This guide explains how to use nim-audit-agent as an MCP (Model Context Protocol) server, enabling AI assistants like Claude to directly use the audit tools.

## What is MCP?

[Model Context Protocol (MCP)](https://modelcontextprotocol.io/) is an open protocol that allows AI assistants to securely connect to external tools and data sources. With MCP, Claude can execute nim-audit tools locally on your machine.

## Prerequisites

- Python 3.11+
- nim-audit-agent installed (`pip install nim-audit-agent`)
- Claude Desktop app (for Claude integration)

## Installation

### 1. Install nim-audit-agent

```bash
# From PyPI (when published)
pip install nim-audit-agent

# Or from source
git clone https://github.com/ashzak/nim-audit-agent.git
cd nim-audit-agent
pip install -e .
```

### 2. Verify MCP server works

```bash
# This should start without errors (Ctrl+C to stop)
nim-audit-mcp
```

## Claude Desktop Integration

### Step 1: Locate Config File

**macOS:**
```
~/Library/Application Support/Claude/claude_desktop_config.json
```

**Windows:**
```
%APPDATA%\Claude\claude_desktop_config.json
```

**Linux:**
```
~/.config/Claude/claude_desktop_config.json
```

### Step 2: Add MCP Server Configuration

Edit the config file and add:

```json
{
  "mcpServers": {
    "nim-audit": {
      "command": "nim-audit-mcp",
      "args": []
    }
  }
}
```

If you have other MCP servers, add nim-audit to the existing `mcpServers` object:

```json
{
  "mcpServers": {
    "existing-server": { ... },
    "nim-audit": {
      "command": "nim-audit-mcp",
      "args": []
    }
  }
}
```

### Step 3: Restart Claude Desktop

Quit and reopen Claude Desktop for the changes to take effect.

### Step 4: Verify Connection

In Claude Desktop, you should see a tools icon (hammer) indicating MCP tools are available. Click it to see the nim-audit tools.

## Available Tools

| Tool | Description | Required Parameters |
|------|-------------|---------------------|
| `gpu_compat` | Check GPU compatibility | `image`, `gpu` |
| `diff_images` | Compare two container versions | `old_image`, `new_image` |
| `analyze_env` | Analyze environment variables | `image` |
| `lint_config` | Lint against security policies | `image` |
| `fingerprint` | Generate behavioral fingerprint | `image`, `endpoint` |
| `fingerprint_compare` | Compare two fingerprints | `source_file`, `target_file` |
| `cluster_scan` | Scan K8s cluster for compatibility | `image` |
| `env_lint` | Lint .env files | `env_file` |
| `env_diff` | Compare two .env files | `old_env_file`, `new_env_file` |
| `env_describe` | Describe an env variable | `variable` |
| `env_registry` | List all known NIM variables | (none) |

## Example Conversations with Claude

### Check GPU Compatibility

**You:** Can you check if nvcr.io/nim/meta/llama3:latest is compatible with A100 GPUs?

**Claude:** I'll check that for you using the gpu_compat tool.
*(Claude executes the tool and returns results with risk assessment)*

### Compare Versions

**You:** Compare nvcr.io/nim/meta/llama3:1.0 to nvcr.io/nim/meta/llama3:1.1 and tell me if there are any breaking changes.

**Claude:** I'll compare those two versions for you.
*(Claude executes diff_images and provides detailed comparison)*

### Security Audit

**You:** Run a security lint on nvcr.io/nim/meta/llama3:latest

**Claude:** I'll check that image against security policies.
*(Claude executes lint_config and reports violations)*

### Environment Analysis

**You:** What environment variables should I configure for nvcr.io/nim/meta/llama3:latest?

**Claude:** Let me analyze the environment configuration for that image.
*(Claude executes analyze_env and provides recommendations)*

## Tool Response Format

Each tool returns:
- **Risk Level**: LOW / MEDIUM / HIGH / CRITICAL
- **Risk Score**: 0-100
- **Findings**: List of facts discovered
- **Recommendations**: Actionable items

Example response:
```
## gpu_compat Results

**Risk Level:** LOW (Score: 12/100)

### Findings

🟢 **[INFO]** GPU A100 is compatible
   All compatibility checks passed for A100

### Recommendations

1. Safe to deploy with standard monitoring
```

## Troubleshooting

### MCP server not starting

```bash
# Check if nim-audit-mcp is in PATH
which nim-audit-mcp

# Try running with full path
python -m nim_audit_agent.mcp.server
```

### Claude not showing tools

1. Ensure config JSON is valid (use a JSON validator)
2. Check Claude Desktop logs for errors
3. Restart Claude Desktop completely (quit, not just close window)

### Permission errors

```bash
# Ensure nim-audit-agent is installed for your user
pip install --user nim-audit-agent
```

### Docker not accessible

The audit tools require Docker to inspect containers:

```bash
# Verify Docker is running
docker ps

# Ensure your user can access Docker
docker run hello-world
```

## Advanced Configuration

### Custom Ollama Host

If using Ollama on a different host:

```json
{
  "mcpServers": {
    "nim-audit": {
      "command": "nim-audit-mcp",
      "args": [],
      "env": {
        "OLLAMA_HOST": "http://your-ollama-host:11434"
      }
    }
  }
}
```

### Using with uvx

If you prefer using uvx (from uv):

```json
{
  "mcpServers": {
    "nim-audit": {
      "command": "uvx",
      "args": ["--from", "nim-audit-agent", "nim-audit-mcp"]
    }
  }
}
```

## Security Considerations

- MCP servers run locally on your machine
- Tools only have access to Docker and local filesystem
- No data is sent to external servers (except if using cloud LLM providers)
- Consider network policies if running in production environments

## Getting Help

- [GitHub Issues](https://github.com/ashzak/nim-audit-agent/issues)
- [MCP Documentation](https://modelcontextprotocol.io/docs)
