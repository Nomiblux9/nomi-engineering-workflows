"""Thin adapters that let the runner invoke different coding-agent CLIs."""

from .base import AdapterError, AgentAdapter, AgentRequest, AgentResponse
from .claude import ClaudeAdapter
from .codex import CodexAdapter
from .dsh import DshAdapter

__all__ = ["AdapterError", "AgentAdapter", "AgentRequest", "AgentResponse", "ClaudeAdapter", "CodexAdapter", "DshAdapter"]
