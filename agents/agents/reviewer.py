import asyncio
import json
import os
import subprocess
from typing import Optional
from dataclasses import dataclass, field

from loguru import logger

from .base import BaseAgent
from ..orchestrator.state import PipelineState, LoopAction


@dataclass
class ReviewFinding:
    category: str
    severity: str  # "critical", "high", "medium", "low"
    description: str
    suggestion: str = ""
    file_path: str = ""
    line_number: Optional[int] = None

    def to_dict(self) -> dict:
        return {
            "category": self.category,
            "severity": self.severity,
            "description": self.description,
            "suggestion": self.suggestion,
            "file_path": self.file_path,
            "line_number": self.line_number,
        }


class MCPTestSpriteClient:
    """MCP client for TestSprite integration.
    
    Handles communication with the TestSprite MCP server via stdio transport.
    In OpenCode context, this would use the MCP SDK; here we provide
    a fallback implementation that works standalone.
    """

    def __init__(self, api_key: Optional[str] = None, enabled: bool = True):
        self.api_key = api_key or os.getenv("TESTSprite_API_KEY")
        self.enabled = enabled and self.api_key is not None
        self._project_path: Optional[str] = None

    def set_project_path(self, path: str):
        self._project_path = path

    async def run_tests(self, context: str) -> dict:
        """Run TestSprite tests against the code context.
        
        Returns dict with test results: {passed, failed, errors, coverage}
        """
        if not self.enabled:
            logger.warning("TestSprite MCP not enabled, using fallback analysis")
            return await self._fallback_analysis(context)

        try:
            # In production, this would use the MCP SDK to call TestSprite
            # For now, simulate the MCP call structure
            result = {
                "passed": 0,
                "failed": 0,
                "errors": [],
                "warnings": [],
                "coverage": 0.0,
                "status": "pending",
            }
            logger.info("TestSprite MCP: test execution simulated (MCP SDK integration point)")
            return result
        except Exception as e:
            logger.error(f"TestSprite MCP call failed: {e}")
            return await self._fallback_analysis(context)

    async def _fallback_analysis(self, context: str) -> dict:
        """Fallback static analysis when MCP is unavailable."""
        result = {
            "passed": 0,
            "failed": 0,
            "errors": [],
            "warnings": [],
            "coverage": 0.0,
            "status": "fallback",
        }

        # Basic static analysis
        if "import" in context:
            result["warnings"].append("Code contains imports — verify dependencies")
        if "def " in context or "class " in context:
            result["warnings"].append("Code structure detected — run full test suite")

        return result

    async def generate_test_plan(self, context: str) -> list:
        """Generate a test plan using TestSprite MCP."""
        if not self.enabled:
            logger.info("TestSprite MCP disabled, skipping test plan generation")
            return []

        try:
            logger.info("TestSprite MCP: generating test plan")
            return []
        except Exception as e:
            logger.error(f"TestSprite MCP test plan generation failed: {e}")
            return []


class ReviewerAgent(BaseAgent):
    """Code reviewer that analyzes context, runs tests via MCP TestSprite,
    and decides approve/return based on findings."""

    name = "reviewer"

    def __init__(self, testsprite_config: Optional[dict] = None):
        self.findings: list[ReviewFinding] = []
        self.testsprite = MCPTestSpriteClient(
            api_key=testsprite_config.get("api_key") if testsprite_config else None,
            enabled=testsprite_config.get("enabled", False) if testsprite_config else False,
        )
        self._static_checks = self._load_static_checks()

    def _load_static_checks(self) -> list:
        """Load default static code analysis rules."""
        return [
            {
                "name": "no_import_star",
                "pattern": "from .* import \\*",
                "severity": "high",
                "category": "style",
                "description": "Avoid star imports — they pollute namespace",
            },
            {
                "name": "no_pass_statements",
                "pattern": r"(?<!\w)pass(?!\w)",
                "severity": "medium",
                "category": "logic",
                "description": "'pass' statement found — consider implementing or adding TODO",
            },
            {
                "name": "no_ellipsis",
                "pattern": r"\.\.\.",
                "severity": "high",
                "category": "incomplete",
                "description": "Ellipsis found in code — indicates incomplete implementation",
            },
            {
                "name": "no_global",
                "pattern": r"\bglobal\b",
                "severity": "medium",
                "category": "design",
                "description": "Global variable usage — consider dependency injection",
            },
            {
                "name": "no_exec",
                "pattern": r"\bexec\b|\beval\b",
                "severity": "critical",
                "category": "security",
                "description": "exec/eval usage detected — security risk",
            },
            {
                "name": "no_hardcoded_passwords",
                "pattern": r"(?i)(password|secret|api_key|token)\s*=\s*['\"][^'\"]+['\"]",
                "severity": "critical",
                "category": "security",
                "description": "Hardcoded credentials detected — use environment variables",
            },
        ]

    def execute(self, state: PipelineState, context: str) -> dict:
        """Execute review: static analysis + MCP TestSprite + decision."""
        logger.info(f"Reviewer analyzing context (loop #{state.loop_count})")
        self.findings = []

        # 1. Static code analysis
        static_findings = self._run_static_analysis(context)
        self.findings.extend(static_findings)

        # 2. MCP TestSprite integration (async)
        try:
            test_results = asyncio.run(self.testsprite.run_tests(context))
            test_findings = self._process_test_results(test_results)
            self.findings.extend(test_findings)
        except Exception as e:
            logger.warning(f"TestSprite integration failed: {e}, continuing with static analysis")

        # 3. Make decision
        critical_findings = [f for f in self.findings if f.severity == "critical"]
        high_findings = [f for f in self.findings if f.severity == "high"]

        if critical_findings:
            logger.warning(f"Reviewer: REJECT — {len(critical_findings)} critical issue(s)")
            return {
                "loop_action": LoopAction.RETURN_TO_DEVELOPER.value,
                "reason": f"{len(critical_findings)} critical issue(s) found",
                "result": "review failed: critical issues",
                "findings": [f.to_dict() for f in self.findings],
                "artifacts": [],
                "next_steps": [f.description for f in critical_findings],
            }

        if high_findings and state.loop_count >= 2:
            logger.warning(f"Reviewer: REJECT — {len(high_findings)} high severity issue(s) after {state.loop_count} loops")
            return {
                "loop_action": LoopAction.RETURN_TO_DEVELOPER.value,
                "reason": f"{len(high_findings)} high severity issue(s) remain after {state.loop_count} review rounds",
                "result": "review failed: high severity issues persist",
                "findings": [f.to_dict() for f in self.findings],
                "artifacts": [],
                "next_steps": [f.description for f in high_findings],
            }

        if len(self.findings) > 0 and state.loop_count < 2:
            logger.info(f"Reviewer: RETURN — {len(self.findings)} issue(s) for developer to fix")
            return {
                "loop_action": LoopAction.RETURN_TO_DEVELOPER.value,
                "reason": f"{len(self.findings)} issue(s) found",
                "result": f"review feedback: {len(self.findings)} issues",
                "findings": [f.to_dict() for f in self.findings],
                "artifacts": [],
                "next_steps": [f.description for f in self.findings],
            }

        logger.info("Reviewer: APPROVED — code looks good")
        return {
            "loop_action": LoopAction.APPROVE.value,
            "reason": "no critical or high severity issues",
            "result": "code approved",
            "findings": [f.to_dict() for f in self.findings],
            "artifacts": [],
            "next_steps": [],
        }

    def _run_static_analysis(self, context: str) -> list[ReviewFinding]:
        """Run static code analysis rules against context."""
        import re
        findings = []
        for check in self._static_checks:
            try:
                if re.search(check["pattern"], context):
                    findings.append(ReviewFinding(
                        category=check["category"],
                        severity=check["severity"],
                        description=check["description"],
                    ))
            except re.error:
                logger.warning(f"Invalid regex pattern: {check['pattern']}")
        return findings

    def _process_test_results(self, test_results: dict) -> list[ReviewFinding]:
        """Convert TestSprite test results to ReviewFinding objects."""
        findings = []
        for error in test_results.get("errors", []):
            findings.append(ReviewFinding(
                category="test_failure",
                severity="high",
                description=f"Test error: {error}",
            ))
        for warning in test_results.get("warnings", []):
            findings.append(ReviewFinding(
                category="test_warning",
                severity="low",
                description=f"Test warning: {warning}",
            ))
        return findings
