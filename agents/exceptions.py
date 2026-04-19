"""Custom exceptions for the agent system."""


class AgentError(Exception):
    """Base exception for all agent errors."""


class AgentTimeoutError(AgentError):
    """Raised when an agent operation times out."""


class AgentAPIError(AgentError):
    """Raised when LLM API call fails."""


class AgentValidationError(AgentError):
    """Raised when agent input validation fails."""


class AgentPipelineError(AgentError):
    """Raised when pipeline execution fails."""
