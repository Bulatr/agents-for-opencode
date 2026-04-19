"""Base agent class with tool support."""
import json
from abc import ABC, abstractmethod
from typing import Optional, Any, List, Dict
from loguru import logger


class BaseAgent(ABC):
    """Base class for all pipeline agents."""

    def __init__(self, name: str = "", model: str = "qwen/qwen3.6-35b-a3b"):
        self.name = name or self.__class__.__name__
        self.model = model
        self._tools: List[Dict[str, Any]] = []

    @abstractmethod
    def execute(self, state, context: str) -> Any:
        """Execute the agent's main task."""
        pass

    def get_tools(self) -> List[Dict[str, Any]]:
        """Return tool definitions for this agent."""
        return self._tools

    def add_tool(self, tool: Dict[str, Any]):
        """Add a tool definition to this agent."""
        self._tools.append(tool)

    def _build_prompt(self, system_prompt: str, user_context: str,
                      tools: list[Dict] | None = None) -> str:
        """Build a prompt with optional tool instructions."""
        prompt = f"System: {system_prompt}\n\n"
        if tools:
            prompt += "Available tools:\n"
            for tool in tools:
                prompt += f"  - {tool.get('name', 'unnamed')}: {tool.get('description', '')}\n"
                if tool.get('parameters'):
                    for param_name, param_info in tool['parameters'].items():
                        param_type = param_info.get('type', 'string')
                        param_desc = param_info.get('description', '')
                        prompt += f"    * {param_name} ({param_type}): {param_desc}\n"
            prompt += "\nUse tools when appropriate to accomplish your task.\n\n"
        prompt += f"Context: {user_context}"
        return prompt

    def _parse_tool_calls(self, response: str) -> List[Dict]:
        """Parse tool calls from agent response."""
        tool_calls = []
        start = response.find("```tool_call")
        if start == -1:
            return tool_calls

        end = response.find("```", start + 1)
        if end == -1:
            return tool_calls

        tool_code = response[start + 12:end].strip()
        try:
            tool_data = json.loads(tool_code)
            tool_calls.append(tool_data)
        except json.JSONDecodeError:
            logger.warning(f"Failed to parse tool call: {tool_code}")
        return tool_calls

    def _default_result(self, result: Any = None, reason: str = "", loop_action: str = "approve", agent: str | None = None) -> dict:
        """Return a standardized result dict."""
        if agent is None:
            agent = getattr(self, "name", "")
        return {"result": result, "reason": reason, "loop_action": loop_action, "agent": agent}


class LLMBackedAgent(BaseAgent):
    """Agent that uses an LLM for reasoning."""

    def __init__(self, name: str = "", model: str = "qwen/qwen3.6-35b-a3b",
                 api_base: str | None = None):
        super().__init__(name, model)
        self.api_base = api_base or self._default_api_base()
        self._llm_client = None

    def _default_api_base(self) -> str:
        """Get API base from environment or return default."""
        import os
        return os.environ.get("LM_STUDIO_BASE_URL", "http://192.168.0.110:1234/v1")

    def _get_llm_client(self):
        """Lazy import and create LLM client."""
        if self._llm_client is None:
            try:
                from openai import OpenAI
                import os
                api_key = os.environ.get("AUTO_AGENT_LM_STUDIO_API_KEY", "")
                self._llm_client = OpenAI(
                    base_url=self.api_base,
                    api_key=api_key,
                )
            except ImportError:
                logger.warning("openai package not installed, LLM calls will be mocked")
                self._llm_client = None
        return self._llm_client

    def _call_llm(self, messages: list, tools: list[Dict] | None = None) -> str:
        """Call the LLM and get a response."""
        client = self._get_llm_client()
        if client is None:
            return self._mock_response(messages)

        try:
            kwargs = {
                "model": self.model,
                "messages": messages,
                "temperature": 0.3,
                "max_tokens": 4096,
            }
            if tools:
                kwargs["tools"] = tools

            response = client.chat.completions.create(**kwargs)
            content = response.choices[0].message.content
            if content is None:
                logger.warning("LLM returned null content")
                return self._mock_response(messages)
            return content
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            return self._mock_response(messages)

    def _mock_response(self, messages: list) -> str:
        """Provide a mock response when LLM is unavailable."""
        last_msg = messages[-1]["content"] if messages else ""
        return f"[MOCK] Processed context: {last_msg[:200]}..."


class Result:
    """Container for agent execution results."""
    def __init__(self, result: Any = None, reason: str = ""):
        self.result = result
        self.reason = reason

    def to_dict(self) -> dict:
        return {"result": self.result, "reason": self.reason}