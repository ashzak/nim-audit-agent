"""Deterministic tools for fact extraction."""

from nim_audit_agent.tools.base import Tool, ToolRegistry, create_default_registry
from nim_audit_agent.tools.diff import DiffTool
from nim_audit_agent.tools.compat import CompatTool
from nim_audit_agent.tools.env import EnvTool
from nim_audit_agent.tools.lint import LintTool
from nim_audit_agent.tools.fingerprint import FingerprintTool, FingerprintCompareTool
from nim_audit_agent.tools.cluster import ClusterTool
from nim_audit_agent.tools.env_advanced import (
    EnvLintTool,
    EnvDiffTool,
    EnvDescribeTool,
    EnvRegistryTool,
)

__all__ = [
    "Tool",
    "ToolRegistry",
    "create_default_registry",
    # Core tools
    "DiffTool",
    "CompatTool",
    "EnvTool",
    "LintTool",
    # Fingerprint tools
    "FingerprintTool",
    "FingerprintCompareTool",
    # Cluster tool
    "ClusterTool",
    # Advanced env tools
    "EnvLintTool",
    "EnvDiffTool",
    "EnvDescribeTool",
    "EnvRegistryTool",
]
