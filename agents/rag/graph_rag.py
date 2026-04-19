"""Graph-based RAG for relationship-aware retrieval."""

from collections import defaultdict
from typing import Optional

from .vector_store import ChromaVectorStore
from .embeddings import EmbeddingService


class KnowledgeNode:
    """Represents a node in the knowledge graph."""

    def __init__(self, node_id: str, label: str, content: str, metadata: Optional[dict] = None):
        self.node_id = node_id
        self.label = label
        self.content = content
        self.metadata = metadata or {}
        self.related_node_ids: list[str] = []

    def to_dict(self) -> dict:
        return {
            "node_id": self.node_id,
            "label": self.label,
            "content": self.content,
            "metadata": self.metadata,
            "related_node_ids": self.related_node_ids,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "KnowledgeNode":
        return cls(
            node_id=data["node_id"],
            label=data["label"],
            content=data["content"],
            metadata=data.get("metadata", {}),
        )


class KnowledgeGraph:
    """Simple in-memory knowledge graph with vector-backed retrieval."""

    def __init__(self):
        self._nodes: dict[str, KnowledgeNode] = {}
        self._edges: list[dict[str, str]] = []
        self._index_by_label: dict[str, list[str]] = defaultdict(list)

    def add_node(self, node: KnowledgeNode) -> None:
        self._nodes[node.node_id] = node
        self._index_by_label[node.label].append(node.node_id)

    def add_edge(self, source_id: str, target_id: str, relation: str = "related_to") -> None:
        if source_id in self._nodes and target_id in self._nodes:
            edge = {"source": source_id, "target": target_id, "relation": relation}
            if edge not in self._edges:
                self._edges.append(edge)
                if target_id not in self._nodes[source_id].related_node_ids:
                    self._nodes[source_id].related_node_ids.append(target_id)
                if source_id not in self._nodes[target_id].related_node_ids:
                    self._nodes[target_id].related_node_ids.append(source_id)

    def get_node(self, node_id: str) -> Optional[KnowledgeNode]:
        return self._nodes.get(node_id)

    def get_related_nodes(self, node_id: str, depth: int = 1) -> list[KnowledgeNode]:
        """Get nodes reachable within the specified hop distance."""
        if node_id not in self._nodes:
            return []

        visited: set[str] = {node_id}
        current_layer = [node_id]

        for _ in range(depth):
            next_layer = []
            for nid in current_layer:
                for related_id in self._nodes[nid].related_node_ids:
                    if related_id not in visited:
                        visited.add(related_id)
                        next_layer.append(related_id)
            current_layer = next_layer
            if not current_layer:
                break

        return [self._nodes[nid] for nid in current_layer if nid in self._nodes]

    def get_nodes_by_label(self, label: str) -> list[KnowledgeNode]:
        ids = self._index_by_label.get(label, [])
        return [self._nodes[nid] for nid in ids if nid in self._nodes]

    def node_count(self) -> int:
        return len(self._nodes)

    def edge_count(self) -> int:
        return len(self._edges)

    def to_dict(self) -> dict:
        return {
            "nodes": [n.to_dict() for n in self._nodes.values()],
            "edges": self._edges,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "KnowledgeGraph":
        graph = cls()
        for node_data in data.get("nodes", []):
            node = KnowledgeNode.from_dict(node_data)
            graph._nodes[node.node_id] = node
            graph._index_by_label[node.label].append(node.node_id)
        for edge in data.get("edges", []):
            graph._edges.append(edge)
        return graph


class GraphRAG:
    """Combines graph traversal with vector search for enhanced retrieval."""

    def __init__(
        self,
        vector_store: Optional[ChromaVectorStore] = None,
        embedding_service: Optional[EmbeddingService] = None,
    ):
        self.graph = KnowledgeGraph()
        self._vector_store = vector_store or ChromaVectorStore(collection_name="graph_rag")
        self._embedding_service = embedding_service or EmbeddingService()

    def index_node(self, node: KnowledgeNode) -> str:
        """Index a knowledge node in both graph and vector store."""
        self.graph.add_node(node)
        self._vector_store.add(
            texts=[node.content],
            metadata=[{"node_id": node.node_id, "label": node.label, **node.metadata}],
            ids=[node.node_id],
        )
        return node.node_id

    def link_nodes(self, source_id: str, target_id: str, relation: str = "related_to") -> None:
        """Create a relationship between two nodes."""
        self.graph.add_edge(source_id, target_id, relation)

    def search(self, query: str, top_k: int = 5, traverse_depth: int = 1) -> list[dict]:
        """Search via vector store, then expand with graph traversal."""
        vector_results = self._vector_store.query(query, top_k=top_k)

        expanded_results = []
        seen_ids = set()

        for result in vector_results:
            node_id = result["metadata"].get("node_id", "")
            if node_id in seen_ids:
                continue
            seen_ids.add(node_id)

            node = self.graph.get_node(node_id)
            related = self.graph.get_related_nodes(node_id, depth=traverse_depth)

            expanded_results.append({
                "primary": result,
                "related_nodes": [n.to_dict() for n in related],
                "hop_count": traverse_depth,
            })

        return expanded_results

    def get_context_for_node(self, node_id: str, include_vector: bool = True) -> dict:
        """Get full context around a specific node."""
        node = self.graph.get_node(node_id)
        if not node:
            return {"node": None, "related": []}

        context = {"node": node.to_dict(), "related": []}

        related = self.graph.get_related_nodes(node_id, depth=2)
        for r in related:
            context["related"].append(r.to_dict())

        if include_vector and self._vector_store:
            vector_results = self._vector_store.query(node.content, top_k=3)
            context["similar"] = vector_results

        return context

    def build_graph_from_texts(
        self,
        texts: list[str],
        labels: Optional[list[str]] = None,
        relations: Optional[list[tuple[int, int, str]]] = None,
    ) -> None:
        """Build a knowledge graph from a list of texts with optional labels and relations."""
        for i, text in enumerate(texts):
            label = labels[i] if labels and i < len(labels) else "document"
            node_id = f"node_{i}"
            node = KnowledgeNode(node_id=node_id, label=label, content=text)
            self.index_node(node)

        if relations:
            for src, tgt, rel in relations:
                self.link_nodes(f"node_{src}", f"node_{tgt}", rel)
