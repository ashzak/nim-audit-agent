"""MCP server exposing nim-audit-agent tools."""

from __future__ import annotations

import json
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from nim_audit_agent.tools import create_default_registry
from nim_audit_agent.facts import FactCollection
from nim_audit_agent.rubric import RiskRubric


def create_server() -> Server:
    """Create and configure the MCP server."""
    server = Server("nim-audit-agent")
    registry = create_default_registry()
    rubric = RiskRubric()

    @server.list_tools()
    async def list_tools() -> list[Tool]:
        """List all available audit tools."""
        tools = []
        for tool in registry.list_tools():
            defn = tool.get_definition()
            
            # Build JSON schema for parameters
            properties = {}
            required = []
            for param in defn.parameters:
                properties[param.name] = {
                    "type": param.type if param.type != "dict" else "object",
                    "description": param.description,
                }
                if param.default is not None:
                    properties[param.name]["default"] = param.default
                if param.required:
                    required.append(param.name)
            
            tools.append(Tool(
                name=defn.name,
                description=defn.description,
                inputSchema={
                    "type": "object",
                    "properties": properties,
                    "required": required,
                },
            ))
        
        return tools

    @server.call_tool()
    async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
        """Execute an audit tool and return results."""
        tool = registry.get(name)
        if tool is None:
            return [TextContent(
                type="text",
                text=f"Error: Unknown tool '{name}'. Available tools: {', '.join(t.name for t in registry.list_tools())}",
            )]
        
        try:
            # Execute the tool
            facts = tool.execute(**arguments)
            
            # Assess risk
            collection = FactCollection()
            collection.add_many(facts)
            assessment = rubric.assess(collection)
            
            # Format results
            result = {
                "tool": name,
                "risk_level": assessment.level.value,
                "risk_score": assessment.score,
                "facts_count": len(facts),
                "facts": [
                    {
                        "category": f.category.value,
                        "severity": f.severity.value,
                        "title": f.title,
                        "detail": f.detail,
                        "data": f.data,
                    }
                    for f in facts
                ],
                "recommendations": assessment.recommendations,
            }
            
            # Also provide a human-readable summary
            summary_lines = [
                f"## {name} Results",
                "",
                f"**Risk Level:** {assessment.level.value.upper()} (Score: {assessment.score}/100)",
                "",
                "### Findings",
                "",
            ]
            
            for fact in facts:
                severity_icon = {
                    "critical": "🔴",
                    "high": "🟠", 
                    "medium": "🟡",
                    "low": "🟢",
                    "info": "ℹ️",
                }.get(fact.severity.value, "•")
                summary_lines.append(f"{severity_icon} **[{fact.severity.value.upper()}]** {fact.title}")
                summary_lines.append(f"   {fact.detail}")
                summary_lines.append("")
            
            if assessment.recommendations:
                summary_lines.extend([
                    "### Recommendations",
                    "",
                ])
                for i, rec in enumerate(assessment.recommendations, 1):
                    summary_lines.append(f"{i}. {rec}")
            
            summary = "\n".join(summary_lines)
            
            return [
                TextContent(type="text", text=summary),
                TextContent(type="text", text=f"\n\n<details><summary>Raw JSON</summary>\n\n```json\n{json.dumps(result, indent=2)}\n```\n</details>"),
            ]
            
        except Exception as e:
            return [TextContent(
                type="text",
                text=f"Error executing {name}: {str(e)}",
            )]

    return server


async def main():
    """Run the MCP server."""
    server = create_server()
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
