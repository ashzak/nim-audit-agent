"""Main agent orchestrator for NIM auditing."""

from __future__ import annotations

import json
import re
from typing import Any

from nim_audit_agent.facts import Fact, FactCollection
from nim_audit_agent.rubric import RiskRubric, RiskAssessment
from nim_audit_agent.tools.base import ToolRegistry, create_default_registry


class NimAuditAgent:
    """AI-powered agent for NIM container auditing.

    The agent follows this flow:
    1. Parse user query
    2. Plan which tools to call
    3. Execute tools to extract facts
    4. Score risk using rubric
    5. Synthesize final report

    Supports multiple LLM providers:
    - Anthropic Claude (default)
    - OpenAI GPT
    - Ollama (local, free)
    - No AI mode (direct tool execution)
    """

    def __init__(
        self,
        provider: str = "anthropic",
        model: str | None = None,
        api_key: str | None = None,
        registry: ToolRegistry | None = None,
        rubric: RiskRubric | None = None,
    ) -> None:
        """Initialize the agent.

        Args:
            provider: LLM provider ('anthropic', 'openai', 'ollama', 'none')
            model: Model name (uses provider default if None)
            api_key: API key for cloud providers
            registry: Tool registry (defaults to all tools)
            rubric: Risk scoring rubric
        """
        self.provider_name = provider.lower()
        self._llm = None
        self._model = model
        self._api_key = api_key
        self.registry = registry or create_default_registry()
        self.rubric = rubric or RiskRubric()
        self._facts = FactCollection()

    @property
    def llm(self) -> Any:
        """Lazy-load LLM provider."""
        if self._llm is None and self.provider_name != "none":
            from nim_audit_agent.llm import get_provider
            self._llm = get_provider(
                provider=self.provider_name,
                model=self._model,
                api_key=self._api_key,
            )
        return self._llm

    def query(self, user_query: str) -> str:
        """Process a user query and return a report.

        Args:
            user_query: Natural language query about NIM containers

        Returns:
            Markdown-formatted report with findings and recommendations
        """
        self._facts = FactCollection(query=user_query)

        # Step 1: Plan tool calls
        if self.provider_name == "none":
            # No AI mode - parse query manually
            tool_calls = self._parse_query_no_ai(user_query)
        else:
            tool_calls = self._plan_tools(user_query)

        # Step 2: Execute tools and collect facts
        for call in tool_calls:
            self._execute_tool_call(call)

        # Step 3: Assess risk
        assessment = self.rubric.assess(self._facts)

        # Step 4: Generate report
        if self.provider_name == "none":
            report = self._generate_report_no_ai(user_query, assessment)
        else:
            report = self._generate_report(user_query, assessment)

        return report

    def _parse_query_no_ai(self, query: str) -> list[dict[str, Any]]:
        """Parse query without AI - extract tool calls from keywords."""
        tool_calls = []
        query_lower = query.lower()

        # Extract image references
        images = re.findall(r'nvcr\.io/[\w/\-:\.]+|[\w/\-]+:\d+\.\d+(?:\.\d+)?', query)

        # Detect diff request
        if any(word in query_lower for word in ['diff', 'compare', 'upgrade', 'vs', 'versus']):
            if len(images) >= 2:
                tool_calls.append({
                    "tool": "diff_images",
                    "args": {"old_image": images[0], "new_image": images[1]}
                })
            elif len(images) == 1:
                tool_calls.append({
                    "tool": "analyze_env",
                    "args": {"image": images[0]}
                })

        # Detect GPU compatibility request
        gpus = re.findall(r'\b(A100|H100|A10|L4|T4|V100|A6000|RTX\s*\d+)\b', query, re.IGNORECASE)
        if gpus and images:
            tool_calls.append({
                "tool": "gpu_compat",
                "args": {"image": images[-1], "gpu": gpus[0].upper()}
            })

        # Detect lint request
        if any(word in query_lower for word in ['lint', 'policy', 'validate', 'check']):
            if images:
                tool_calls.append({
                    "tool": "lint_config",
                    "args": {"image": images[-1]}
                })

        # Detect env analysis
        if any(word in query_lower for word in ['env', 'environment', 'config', 'analyze']):
            if images:
                tool_calls.append({
                    "tool": "analyze_env",
                    "args": {"image": images[-1]}
                })

        # Detect cluster scan
        if any(word in query_lower for word in ['cluster', 'kubernetes', 'k8s', 'nodes']):
            if images:
                tool_calls.append({
                    "tool": "cluster_scan",
                    "args": {"image": images[-1]}
                })

        # Default: if we have an image but no specific request, do basic analysis
        if not tool_calls and images:
            tool_calls.append({
                "tool": "analyze_env",
                "args": {"image": images[0]}
            })
            tool_calls.append({
                "tool": "lint_config",
                "args": {"image": images[0]}
            })

        return tool_calls

    def _plan_tools(self, query: str) -> list[dict[str, Any]]:
        """Use LLM to plan which tools to call."""
        tools_prompt = self.registry.to_prompt_str()

        system_prompt = f"""You are a NIM container auditing agent. Plan which tools to call for user queries about NVIDIA NIM containers.

{tools_prompt}

IMPORTANT RULES:
1. ALWAYS run lint_config for any image to check policy compliance
2. ALWAYS run gpu_compat if a GPU is mentioned
3. ALWAYS run analyze_env to check environment configuration
4. Run diff_images when comparing two versions

Output a JSON array of tool calls:
- "tool": tool name
- "args": arguments dict

Example for "Check A100 for nvcr.io/nim/llama3:latest":
[
  {{"tool": "gpu_compat", "args": {{"image": "nvcr.io/nim/llama3:latest", "gpu": "A100"}}}},
  {{"tool": "lint_config", "args": {{"image": "nvcr.io/nim/llama3:latest"}}}},
  {{"tool": "analyze_env", "args": {{"image": "nvcr.io/nim/llama3:latest"}}}}
]

Output ONLY valid JSON array. No explanations."""

        content = self.llm.chat(system_prompt, query, max_tokens=1024)

        try:
            # Try to find JSON array in response
            match = re.search(r'\[.*\]', content, re.DOTALL)
            if match:
                return json.loads(match.group())
            return []
        except json.JSONDecodeError:
            return []

    def _execute_tool_call(self, call: dict[str, Any]) -> None:
        """Execute a single tool call and collect facts."""
        tool_name = call.get("tool", "")
        args = call.get("args", {})

        tool = self.registry.get(tool_name)
        if tool is None:
            return

        # Validate required parameters before calling
        defn = tool.get_definition()
        missing = []
        for param in defn.parameters:
            if param.required and param.name not in args:
                missing.append(param.name)

        if missing:
            # Skip tools with missing required args instead of failing
            return

        self._facts.tools_called.append(tool_name)

        try:
            facts = tool.execute(**args)
            self._facts.add_many(facts)
        except Exception as e:
            # Create error fact
            import uuid
            from nim_audit_agent.facts import FactCategory, FactSeverity
            self._facts.add(Fact(
                id=str(uuid.uuid4()),
                category=FactCategory.CONFIG,
                source=tool_name,
                title=f"Tool execution failed: {tool_name}",
                detail=str(e),
                severity=FactSeverity.HIGH,
            ))

    def _generate_report_no_ai(self, query: str, assessment: RiskAssessment) -> str:
        """Generate report without AI - structured template."""
        # Check if we couldn't parse any tools from the query
        if not self._facts.tools_called and not self._facts.facts:
            return self._generate_help_message(query)

        lines = [
            "# NIM Audit Report",
            "",
            f"**Query:** {query}",
            "",
            "## Summary",
            "",
            assessment.summary,
            "",
            "## Risk Level",
            "",
            f"**{assessment.level.value.upper()}** (Score: {assessment.score}/100)",
            "",
            "## Key Findings",
            "",
        ]

        # Group facts by severity
        for fact in self._facts.facts:
            if fact.severity.value in ('critical', 'high'):
                lines.append(f"- **[{fact.severity.value.upper()}]** {fact.title}: {fact.detail}")

        lines.extend([
            "",
            "## Recommendations",
            "",
        ])
        for rec in assessment.recommendations:
            lines.append(f"1. {rec}")

        lines.extend([
            "",
            "## Details",
            "",
            f"Tools executed: {', '.join(self._facts.tools_called)}",
            f"Total facts: {len(self._facts.facts)}",
            "",
            "---",
            "*Generated by nim-audit-agent (no-AI mode)*",
        ])

        return "\n".join(lines)

    def _generate_report(self, query: str, assessment: RiskAssessment) -> str:
        """Use LLM to generate final report from facts and assessment."""
        facts_prompt = self._facts.to_prompt_str()
        risk_prompt = assessment.to_prompt_str()

        system_prompt = """You are a NIM container auditing agent generating a final report.

Based on the collected facts and risk assessment, generate a clear, actionable report.

Format your report as:
1. **Summary** - One paragraph overview
2. **Risk Level** - State the risk level and key reasons
3. **Key Findings** - Bullet points of important findings
4. **Recommendations** - Prioritized action items
5. **Details** - Any technical details that support the findings

Be concise but thorough. Focus on actionable insights."""

        user_prompt = f"""Original Query: {query}

{facts_prompt}

{risk_prompt}

Generate the audit report."""

        return self.llm.chat(system_prompt, user_prompt, max_tokens=2048)

    def run_tools(self, tool_calls: list[dict[str, Any]]) -> tuple[FactCollection, RiskAssessment]:
        """Run specific tools directly without AI.

        Args:
            tool_calls: List of tool calls with 'tool' and 'args' keys

        Returns:
            Tuple of (FactCollection, RiskAssessment)
        """
        self._facts = FactCollection()

        for call in tool_calls:
            self._execute_tool_call(call)

        assessment = self.rubric.assess(self._facts)
        return self._facts, assessment

    def get_facts(self) -> FactCollection:
        """Get the collected facts from the last query."""
        return self._facts

    def _generate_help_message(self, query: str) -> str:
        """Generate a helpful error message when query can't be parsed."""
        return f"""# Unable to Process Query

**Your query:** {query}

## What went wrong

I couldn't find enough information in your query to run any audit tools. In **no-AI mode**, I need explicit image references to analyze.

## How to fix

Please include a **full NIM image reference** in your query. Examples:

### Check GPU compatibility
```
Check A100 compatibility for nvcr.io/nim/meta/llama-3.2-1b-instruct:latest
```

### Compare two versions
```
Compare nvcr.io/nim/meta/llama-3.2-1b-instruct:1.8.3 to nvcr.io/nim/meta/llama-3.2-1b-instruct:latest
```

### Analyze a container
```
Analyze nvcr.io/nim/meta/llama-3.2-1b-instruct:latest
```

### Run a specific tool
Use the CLI to run tools directly:
```bash
nim-audit-agent run gpu_compat --image nvcr.io/nim/meta/llama3:latest --gpu A100
nim-audit-agent run diff_images --old image:v1.0 --new image:v1.1
```

## Tip

For more flexible queries, use an AI provider:
```bash
nim-audit-agent ask "your question" --provider ollama
```

---
*Need help? Run `nim-audit-agent --help` for available commands.*
"""

    def get_tools(self) -> list[str]:
        """Get list of available tool names."""
        return [t.name for t in self.registry.list_tools()]
