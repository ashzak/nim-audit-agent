"""FastAPI server for nim-audit-agent."""

from __future__ import annotations

import asyncio
from typing import Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Global agent instance
_agent = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize agent on startup."""
    global _agent
    from nim_audit_agent import NimAuditAgent
    _agent = NimAuditAgent(provider="none")  # Default to no-AI for speed
    yield


app = FastAPI(
    title="NIM Audit Agent API",
    description="AI-powered NVIDIA NIM container auditing",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response models
class QueryRequest(BaseModel):
    query: str
    provider: str = "none"
    model: str | None = None


class QueryResponse(BaseModel):
    report: str
    facts_count: int
    tools_called: list[str]
    risk_level: str
    risk_score: int


class ToolRunRequest(BaseModel):
    tool: str
    args: dict[str, Any]


class FactResponse(BaseModel):
    id: str
    category: str
    title: str
    detail: str
    severity: str
    data: dict[str, Any]


class ToolRunResponse(BaseModel):
    facts: list[FactResponse]
    risk_level: str
    risk_score: int


class ToolInfo(BaseModel):
    name: str
    description: str
    parameters: list[dict[str, Any]]


class ProviderInfo(BaseModel):
    name: str
    description: str
    available: bool
    models: list[str] | None = None


@app.get("/")
async def root():
    """Health check."""
    return {"status": "ok", "service": "nim-audit-agent"}


@app.get("/tools", response_model=list[ToolInfo])
async def list_tools():
    """List available tools."""
    from nim_audit_agent.tools import create_default_registry

    registry = create_default_registry()
    tools = []

    for tool in registry.list_tools():
        defn = tool.get_definition()
        tools.append(ToolInfo(
            name=defn.name,
            description=defn.description,
            parameters=[
                {
                    "name": p.name,
                    "type": p.type,
                    "description": p.description,
                    "required": p.required,
                    "default": p.default,
                }
                for p in defn.parameters
            ],
        ))

    return tools


@app.get("/providers", response_model=list[ProviderInfo])
async def list_providers():
    """List available LLM providers."""
    import os

    providers = [
        ProviderInfo(
            name="none",
            description="No AI - Direct tool execution",
            available=True,
        ),
        ProviderInfo(
            name="anthropic",
            description="Claude (Sonnet 4)",
            available=bool(os.getenv("ANTHROPIC_API_KEY")),
        ),
        ProviderInfo(
            name="openai",
            description="GPT-4o",
            available=bool(os.getenv("OPENAI_API_KEY")),
        ),
    ]

    # Check Ollama
    try:
        import httpx
        resp = httpx.get("http://localhost:11434/api/tags", timeout=2.0)
        if resp.status_code == 200:
            models = [m["name"] for m in resp.json().get("models", [])]
            providers.append(ProviderInfo(
                name="ollama",
                description="Local models",
                available=True,
                models=models,
            ))
        else:
            providers.append(ProviderInfo(
                name="ollama",
                description="Local models",
                available=False,
            ))
    except Exception:
        providers.append(ProviderInfo(
            name="ollama",
            description="Local models (not running)",
            available=False,
        ))

    return providers


@app.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """Run a natural language query."""
    from nim_audit_agent import NimAuditAgent

    try:
        # Run in thread pool to not block
        loop = asyncio.get_event_loop()

        def run_query():
            agent = NimAuditAgent(
                provider=request.provider,
                model=request.model,
            )
            report = agent.query(request.query)
            facts = agent.get_facts()
            assessment = agent.rubric.assess(facts)
            return report, facts, assessment

        report, facts, assessment = await loop.run_in_executor(None, run_query)

        return QueryResponse(
            report=report,
            facts_count=len(facts.facts),
            tools_called=facts.tools_called,
            risk_level=assessment.level.value,
            risk_score=assessment.score,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/run", response_model=ToolRunResponse)
async def run_tool(request: ToolRunRequest):
    """Run a specific tool directly."""
    from nim_audit_agent.tools import create_default_registry
    from nim_audit_agent.facts import FactCollection
    from nim_audit_agent.rubric import RiskRubric

    registry = create_default_registry()
    tool = registry.get(request.tool)

    if not tool:
        raise HTTPException(status_code=404, detail=f"Tool not found: {request.tool}")

    try:
        # Run in thread pool
        loop = asyncio.get_event_loop()

        def run():
            facts = tool.execute(**request.args)
            collection = FactCollection()
            collection.add_many(facts)
            rubric = RiskRubric()
            assessment = rubric.assess(collection)
            return facts, assessment

        facts, assessment = await loop.run_in_executor(None, run)

        return ToolRunResponse(
            facts=[
                FactResponse(
                    id=f.id,
                    category=f.category.value,
                    title=f.title,
                    detail=f.detail,
                    severity=f.severity.value,
                    data=f.data,
                )
                for f in facts
            ],
            risk_level=assessment.level.value,
            risk_score=assessment.score,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def main():
    """Run the server."""
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)


if __name__ == "__main__":
    main()
