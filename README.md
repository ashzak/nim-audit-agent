# nim-audit-agent

AI-powered agent for NVIDIA NIM container auditing. Provides comprehensive security, compatibility, and configuration analysis for NIM containers with intelligent risk assessment.

## Features

- **Multi-provider LLM support**: Anthropic (Claude), OpenAI (GPT-4), Ollama (local), or no-AI mode
- **11 audit tools** covering diff, compatibility, config analysis, linting, and more
- **Risk assessment** with severity scoring (0-100 scale)
- **Multiple interfaces**: CLI, FastAPI REST API, React web UI
- **Actionable reports** with prioritized recommendations

## Prerequisites

### Required

- **Python 3.11+**
- **Docker** - For container inspection
- **nim-audit** - Base auditing library (`pip install nim-audit`)

### Optional

- **Ollama** - For local AI inference (free, recommended)
- **Node.js 18+** - For React web UI
- **NGC API Key** - For pulling NIM images from NVIDIA registry
- **Anthropic/OpenAI API Key** - For cloud AI providers

## Installation

### From Source

```bash
# Clone the repository
git clone https://github.com/ashzak/nim-audit-agent.git
cd nim-audit-agent

# Install Python package
pip install -e .

# (Optional) Install UI dependencies
cd ui && npm install
```

### Verify Installation

```bash
nim-audit-agent --help
nim-audit-agent tools
nim-audit-agent providers
```

## Quick Start

### CLI - One-shot Query

```bash
# Check GPU compatibility
nim-audit-agent ask "Check A100 compatibility for nvcr.io/nim/meta/llama3:latest"

# Compare two versions
nim-audit-agent ask "Compare nvcr.io/nim/meta/llama3:1.0 to nvcr.io/nim/meta/llama3:1.1"

# Use specific provider
nim-audit-agent ask "Analyze nvcr.io/nim/meta/llama3:latest" --provider ollama
```

### CLI - Interactive Chat

```bash
nim-audit-agent chat
nim-audit-agent chat --provider ollama
```

### CLI - Direct Tool Execution

```bash
# Run specific tools without AI
nim-audit-agent run gpu_compat --image nvcr.io/nim/meta/llama3:latest --gpu A100
nim-audit-agent run diff_images --old image:v1.0 --new image:v1.1
nim-audit-agent run env_describe --var NIM_MAX_BATCH_SIZE
```

### Web UI

```bash
# Terminal 1: Start API server
nim-audit-server

# Terminal 2: Start React UI
cd ui && npm run dev
```

Open http://localhost:5173 in your browser.

## LLM Providers

| Provider | Speed | Quality | Cost | Setup |
|----------|-------|---------|------|-------|
| `none` | Instant | Basic | Free | None |
| `ollama` | 5-30s | Good | Free | Install Ollama |
| `anthropic` | 3-5s | Excellent | Paid | Set ANTHROPIC_API_KEY |
| `openai` | 3-5s | Excellent | Paid | Set OPENAI_API_KEY |

### Setting up Ollama (Recommended)

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Pull a model (kimi-k2.5 recommended for best results)
ollama pull kimi-k2.5

# Or use a smaller/faster model
ollama pull llama3.2:3b
```

### Setting up Cloud Providers

```bash
# Anthropic
export ANTHROPIC_API_KEY="your-key-here"

# OpenAI
export OPENAI_API_KEY="your-key-here"
```

## Available Tools

| Tool | Description |
|------|-------------|
| `diff_images` | Compare two NIM container versions |
| `gpu_compat` | Check GPU compatibility (A100, H100, A10, L4, T4, etc.) |
| `analyze_env` | Analyze environment variables and their impacts |
| `lint_config` | Lint configuration against security policies |
| `fingerprint` | Generate behavioral fingerprint via runtime testing |
| `fingerprint_compare` | Compare two behavioral fingerprints |
| `cluster_scan` | Scan Kubernetes cluster nodes for GPU compatibility |
| `env_lint` | Lint .env files against NIM variable registry |
| `env_diff` | Compare two .env files with risk assessment |
| `env_describe` | Get detailed info about a NIM environment variable |
| `env_registry` | List all known NIM environment variables |

## API Reference

### REST Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Health check |
| GET | `/tools` | List available tools |
| GET | `/providers` | List LLM providers |
| POST | `/query` | Run natural language query |
| POST | `/run` | Run specific tool directly |

### Query Request

```bash
curl -X POST http://localhost:8080/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Check A100 compatibility for nvcr.io/nim/meta/llama3:latest",
    "provider": "ollama"
  }'
```

### Tool Run Request

```bash
curl -X POST http://localhost:8080/run \
  -H "Content-Type: application/json" \
  -d '{
    "tool": "gpu_compat",
    "args": {"image": "nvcr.io/nim/meta/llama3:latest", "gpu": "A100"}
  }'
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `ANTHROPIC_API_KEY` | Anthropic API key | - |
| `OPENAI_API_KEY` | OpenAI API key | - |
| `OLLAMA_HOST` | Ollama server URL | http://localhost:11434 |

## Example Queries

```bash
# GPU Compatibility
"Check A100 compatibility for nvcr.io/nim/meta/llama3:latest"
"Is this image compatible with H100 GPUs?"

# Version Comparison
"Compare nvcr.io/nim/meta/llama3:1.8.3 to nvcr.io/nim/meta/llama3:latest"
"What changed between v1.0 and v1.1?"

# Configuration Analysis
"Analyze environment config for nvcr.io/nim/meta/llama3:latest"
"What environment variables should I set?"

# Security Linting
"Lint nvcr.io/nim/meta/llama3:latest against security policies"
"Check for policy violations"
```

## Risk Levels

| Level | Score | Description |
|-------|-------|-------------|
| LOW | 0-25 | Safe to deploy with standard monitoring |
| MEDIUM | 26-50 | Review findings before deployment |
| HIGH | 51-75 | Address issues before deployment |
| CRITICAL | 76-100 | Do not deploy without remediation |

## Project Structure

```
nim-audit-agent/
├── src/nim_audit_agent/
│   ├── __init__.py
│   ├── agent.py          # Main agent orchestrator
│   ├── cli.py            # CLI interface (Typer)
│   ├── llm.py            # LLM provider abstraction
│   ├── facts.py          # Fact data structures
│   ├── rubric.py         # Risk scoring logic
│   ├── tools/            # Audit tools
│   │   ├── base.py       # Tool protocol & registry
│   │   ├── diff.py       # Container diff
│   │   ├── compat.py     # GPU compatibility
│   │   ├── env.py        # Environment analysis
│   │   ├── lint.py       # Policy linting
│   │   ├── fingerprint.py # Behavioral fingerprinting
│   │   ├── cluster.py    # K8s cluster scanning
│   │   └── env_advanced.py # Advanced env tools
│   └── api/
│       └── server.py     # FastAPI server
├── ui/                   # React web UI
│   ├── src/
│   │   ├── App.jsx
│   │   └── index.css
│   └── package.json
├── pyproject.toml
└── README.md
```

## MCP Server (Model Context Protocol)

nim-audit-agent can run as an MCP server, allowing AI assistants like Claude to use the audit tools directly.

### Configuration for Claude Desktop

Add to your Claude Desktop config (`~/Library/Application Support/Claude/claude_desktop_config.json`):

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

Or if using uvx:

```json
{
  "mcpServers": {
    "nim-audit": {
      "command": "uvx",
      "args": ["nim-audit-agent", "mcp"]
    }
  }
}
```

### Available MCP Tools

All 11 audit tools are exposed via MCP:
- `gpu_compat` - Check GPU compatibility
- `diff_images` - Compare container versions
- `analyze_env` - Analyze environment variables
- `lint_config` - Lint against policies
- `fingerprint` - Generate behavioral fingerprint
- `cluster_scan` - Scan Kubernetes cluster
- And more...

### Running Standalone

```bash
# Run MCP server directly
nim-audit-mcp

# Or with Python
python -m nim_audit_agent.mcp.server
```

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Lint
ruff check src/

# Type check
mypy src/
```

## License

MIT License - see LICENSE file for details.

## Related Projects

- [nim-audit](https://github.com/ashzak/nim-audit) - Base NIM auditing library
