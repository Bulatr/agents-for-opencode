"""Agentic and collaborative search capabilities."""
import asyncio
import os
from pathlib import Path
from typing import Optional, Any, List, Dict
from loguru import logger

from .base import BaseAgent, LLMBackedAgent
from ..rag.vector_store import VectorStore


class AgenticSearchAgent(LLMBackedAgent):
    """Agent capable of searching across multiple sources and collaborating with other agents."""

    name = "search"

    def __init__(self, config=None, model: str = "qwen/qwen3.6-35b-a3b", api_base: str = "http://192.168.0.110:1234/v1"):
        super().__init__(name, model, api_base)
        self._vector_store: Optional[VectorStore] = None
        self._sources = ["rag", "filesystem", "web"]

    def _get_vector_store(self) -> Optional[VectorStore]:
        if self._vector_store is None:
            try:
                self._vector_store = VectorStore()
            except Exception as e:
                logger.warning(f"Vector store unavailable: {e}")
        return self._vector_store

    def execute(self, state, context: str) -> dict:
        """Execute search query across available sources."""
        logger.info(f"Agentic search for: {context[:100]}...")

        query = context  # context here is the search query

        results = self.multi_source_search(context, self._sources)

        if not results:
            return self._default_result(
                result=[{"query": context, "results": [], "source": "none"}],
                reason="no results found",
            )

        return self._default_result(
            result=results,
            reason=f"found {len(results)} results",
        )

    def multi_source_search(self, query: str, sources: List[str]) -> List[Dict[str, Any]]:
        """Search across multiple sources: rag, filesystem, web."""
        results = []

        if "rag" in sources:
            rag_results = self._search_rag(query)
            results.extend(rag_results)

        if "filesystem" in sources:
            fs_results = self._search_filesystem(query)
            results.extend(fs_results)

        if "web" in sources:
            web_results = self._search_web(query)
            results.extend(web_results)

        return self._rank_results(results, query)

    def _search_rag(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Search using vector store (RAG)."""
        results = []
        store = self._get_vector_store()

        if store is None:
            logger.debug("RAG store not available")
            return results

        try:
            search_results = store.search(query, top_k)
            for i, (doc, score) in enumerate(search_results):
                results.append({
                    "source": "rag",
                    "query": query,
                    "content": doc.page_content if hasattr(doc, "page_content") else str(doc),
                    "score": score,
                    "type": "document",
                })
        except Exception as e:
            logger.warning(f"RAG search failed: {e}")

        return results

    def _search_filesystem(self, query: str, extensions: List[str] = None) -> List[Dict[str, Any]]:
        """Search files in project directory."""
        results = []
        extensions = extensions or [".py", ".md", ".json", ".txt", ".yaml", ".yml"]

        try:
            project_root = Path.cwd()
            query_lower = query.lower()

            for ext in extensions:
                for file_path in project_root.rglob(f"*{ext}"):
                    if self._should_ignore(file_path):
                        continue

                    try:
                        content = file_path.read_text(encoding="utf-8", errors="ignore")
                        if query_lower in content.lower():
                            results.append({
                                "source": "filesystem",
                                "query": query,
                                "file": str(file_path.relative_to(project_root)),
                                "type": "file",
                            })
                    except Exception:
                        continue

        except Exception as e:
            logger.warning(f"Filesystem search failed: {e}")

        return results[:10]

    def _should_ignore(self, path: Path) -> bool:
        ignore_dirs = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv", "venv", ".diff"}
        ignore_prefixes = (".",)

        if any(part in ignore_dirs for part in path.parts):
            return True

        if path.name.startswith(ignore_prefixes):
            return True

        if path.parent.name == ".diff":
            return True

        return False

    def _search_web(self, query: str, num_results: int = 3) -> List[Dict[str, Any]]:
        """Optional web search using Exa API or similar."""
        results = []

        try:
            from exa import AsyncExa
            exa = AsyncExa()
            search_response = asyncio.run(
                exa.search(query, num_results=num_results)
            )
            for result in search_response.results:
                results.append({
                    "source": "web",
                    "query": query,
                    "title": result.title,
                    "url": result.url,
                    "type": "web",
                })
        except ImportError:
            logger.debug("Exa not installed, skipping web search")
        except Exception as e:
            logger.warning(f"Web search failed: {e}")

        return results

    def _rank_results(self, results: List[Dict], query: str) -> List[Dict]:
        """Rank and deduplicate search results."""
        if not results:
            return []

        seen = set()
        ranked = []

        for r in results:
            key = f"{r.get('source')}:{r.get('file', '')}:{r.get('url', '')[:50]}"
            if key in seen:
                continue
            seen.add(key)

            score = r.get("score", 0.5)
            if r.get("source") == "rag":
                r["rank_score"] = score * 0.9
            elif r.get("source") == "filesystem":
                r["rank_score"] = 0.7
            else:
                r["rank_score"] = 0.5

            ranked.append(r)

        ranked.sort(key=lambda x: x.get("rank_score", 0), reverse=True)
        return ranked[:20]

    def collaborative_search(self, query: str, agents: List["BaseAgent"]) -> List[Dict[str, Any]]:
        """Search collaboratively with other agents."""
        results = []

        def search_with_agent(agent: BaseAgent):
            try:
                agent_result = agent.execute(None, query)
                if agent_result:
                    return {"agent": agent.name, "result": agent_result}
            except Exception as e:
                logger.warning(f"Agent {agent.name} search failed: {e}")
            return None

        try:
            futures = [asyncio.to_thread(search_with_agent, a) for a in agents]
            agent_results = asyncio.run(asyncio.gather(*futures, return_exceptions=True))

            for r in agent_results:
                if r is not None and not isinstance(r, Exception):
                    results.append(r)

        except Exception as e:
            logger.warning(f"Collaborative search failed: {e}")

        return results


def search_codebase(query: str, extensions: List[str] = None) -> List[Dict]:
    """Helper function to search codebase."""
    agent = AgenticSearchAgent()
    return agent.multi_source_search(query, ["filesystem", "rag"])