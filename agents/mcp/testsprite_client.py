"""TestSprite MCP client for running tests via MCP protocol."""
import subprocess
import json
import os
from typing import Optional
from loguru import logger


class TestSpriteClient:
    """Client for TestSprite MCP integration."""

    def __init__(self, api_key: str, project_path: str = "./", local_port: int = 5173):
        self.api_key = api_key
        self.project_path = project_path
        self.local_port = local_port

    def _run_mcp_tool(self, tool_name: str, arguments: dict) -> dict:
        """Run a TestSprite MCP tool via subprocess."""
        env = os.environ.copy()
        env["API_KEY"] = self.api_key

        cmd = [
            "npx", "-y",
            "@testsprite/testsprite-mcp@latest",
            "--stdio",
        ]

        # Build JSON-RPC message
        message = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments,
            },
        }

        try:
            process = subprocess.run(
                cmd,
                input=json.dumps(message),
                capture_output=True,
                text=True,
                timeout=120,
                env=env,
                cwd=self.project_path,
            )

            if process.returncode != 0:
                logger.warning(f"TestSprite MCP tool '{tool_name}' failed: {process.stderr}")
                return {"error": process.stderr}

            result = json.loads(process.stdout)
            return result.get("result", {})

        except subprocess.TimeoutExpired:
            logger.error(f"TestSprite MCP tool '{tool_name}' timed out")
            return {"error": "timeout"}
        except Exception as e:
            logger.error(f"Error running TestSprite MCP tool '{tool_name}': {e}")
            return {"error": str(e)}

    def run_tests(self, project_name: str, project_path: str,
                  test_ids: list = None, additional_instruction: str = "",
                  server_mode: str = "development") -> dict:
        """Run TestSprite tests for a project."""
        test_ids = test_ids or []
        arguments = {
            "projectName": project_name,
            "projectPath": project_path,
            "testIds": test_ids,
            "additionalInstruction": additional_instruction,
            "serverMode": server_mode,
        }
        return self._run_mcp_tool("testsprite_generate_code_and_execute", arguments)

    def generate_test_plan(self, project_path: str, need_login: bool = True) -> dict:
        """Generate a test plan using TestSprite."""
        arguments = {
            "projectPath": project_path,
            "needLogin": need_login,
        }
        return self._run_mcp_tool("testsprite_generate_frontend_test_plan", arguments)

    def bootstrap_project(self, local_port: int, test_type: str,
                          project_path: str, test_scope: str = "codebase") -> dict:
        """Bootstrap TestSprite for a project."""
        arguments = {
            "localPort": local_port,
            "type": test_type,
            "projectPath": project_path,
            "testScope": test_scope,
        }
        return self._run_mcp_tool("testsprite_bootstrap", arguments)

    def generate_prd(self, project_path: str) -> dict:
        """Generate a structured PRD."""
        arguments = {"projectPath": project_path}
        return self._run_mcp_tool("testsprite_generate_standardized_prd", arguments)


class TestSpriteMCP:
    """MCP wrapper for TestSprite integration."""

    def __init__(self, api_key: str, project_path: str = "./", local_port: int = 5173):
        self.client = TestSpriteClient(api_key, project_path, local_port)

    def run_tests_for_agent(self, agent_name: str, task: str, **kwargs) -> dict:
        """Run tests as part of an agent's workflow."""
        logger.info(f"[TestSprite] Running tests for agent: {agent_name}")
        return self.client.run_tests(
            project_name="multi-agent-system",
            project_path=kwargs.get("project_path", self.client.project_path),
            additional_instruction=kwargs.get("additional_instruction", ""),
            server_mode=kwargs.get("server_mode", "development"),
        )

    def generate_test_plan_for_agent(self, agent_name: str, **kwargs) -> dict:
        """Generate test plan as part of an agent's workflow."""
        logger.info(f"[TestSprite] Generating test plan for agent: {agent_name}")
        return self.client.generate_test_plan(
            project_path=kwargs.get("project_path", self.client.project_path),
            need_login=kwargs.get("need_login", False),
        )

    def bootstrap_for_agent(self, agent_name: str, test_type: str = "backend", **kwargs) -> dict:
        """Bootstrap TestSprite for a project."""
        logger.info(f"[TestSprite] Bootstrapping for agent: {agent_name}")
        return self.client.bootstrap_project(
            local_port=kwargs.get("local_port", self.client.local_port),
            test_type=test_type,
            project_path=kwargs.get("project_path", self.client.project_path),
            test_scope=kwargs.get("test_scope", "codebase"),
        )
