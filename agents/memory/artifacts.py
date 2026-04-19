"""Artifact management for tracking files and outputs across the pipeline."""

import json
import time
import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from loguru import logger


@dataclass
class Artifact:
    """Represents a file or output artifact produced by an agent."""
    name: str
    artifact_type: str  # "file", "code", "document", "test", "config"
    content: str
    agent_name: str
    stage: str
    version: int = 1
    metadata: dict = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    checksum: str = ""

    def __post_init__(self):
        if not self.checksum:
            self.checksum = hashlib.sha256(self.content.encode()).hexdigest()[:16]

    def bump_version(self) -> None:
        self.version += 1
        self.updated_at = time.time()

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "type": self.artifact_type,
            "content": self.content,
            "agent": self.agent_name,
            "stage": self.stage,
            "version": self.version,
            "metadata": self.metadata,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "checksum": self.checksum,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Artifact":
        return cls(
            name=data["name"],
            artifact_type=data["type"],
            content=data["content"],
            agent_name=data["agent"],
            stage=data["stage"],
            version=data.get("version", 1),
            metadata=data.get("metadata", {}),
            created_at=data.get("created_at", time.time()),
            updated_at=data.get("updated_at", time.time()),
            checksum=data.get("checksum", ""),
        )


class ArtifactManager:
    """Manages artifacts produced and consumed by agents in the pipeline."""

    def __init__(self, storage_dir: Optional[str] = None):
        self._artifacts: dict[str, Artifact] = {}
        self._by_name: dict[str, list[Artifact]] = {}
        self._storage_dir = Path(storage_dir) if storage_dir else None
        if self._storage_dir:
            self._storage_dir.mkdir(parents=True, exist_ok=True)

    def register(self, artifact: Artifact) -> str:
        """Register an artifact and optionally persist it."""
        self._artifacts[artifact.checksum] = artifact

        if artifact.name not in self._by_name:
            self._by_name[artifact.name] = []
        self._by_name[artifact.name].append(artifact)

        if self._storage_dir:
            artifact_path = self._storage_dir / f"{artifact.name}_v{artifact.version}.json"
            try:
                artifact_path.write_text(json.dumps(artifact.to_dict(), indent=2))
            except OSError as e:
                logger.warning(f"Failed to save artifact to disk: {e}")

        return artifact.checksum

    def get(self, checksum: Optional[str] = None, name: Optional[str] = None, version: Optional[int] = None) -> Optional[Artifact]:
        """Retrieve an artifact by checksum or name+version."""
        if checksum and checksum in self._artifacts:
            return self._artifacts[checksum]

        if name and name in self._by_name:
            artifacts = self._by_name[name]
            if version:
                for a in artifacts:
                    if a.version == version:
                        return a
                return None
            return artifacts[-1]

        return None

    def get_all_by_name(self, name: str) -> list[Artifact]:
        return list(self._by_name.get(name, []))

    def get_all_by_stage(self, stage: str) -> list[Artifact]:
        return [a for a in self._artifacts.values() if a.stage == stage]

    def get_all_by_agent(self, agent: str) -> list[Artifact]:
        return [a for a in self._artifacts.values() if a.agent_name == agent]

    def update(self, artifact: Artifact) -> str:
        """Update an existing artifact."""
        artifact.bump_version()
        return self.register(artifact)

    def remove(self, checksum: str) -> bool:
        """Remove an artifact."""
        if checksum in self._artifacts:
            artifact = self._artifacts.pop(checksum)
            if artifact.name in self._by_name:
                self._by_name[artifact.name] = [
                    a for a in self._by_name[artifact.name] if a.checksum != checksum
                ]
                if not self._by_name[artifact.name]:
                    del self._by_name[artifact.name]
            return True
        return False

    def list_all(self) -> list[dict]:
        """List all artifacts as dicts."""
        return [a.to_dict() for a in self._artifacts.values()]

    def summary(self) -> dict:
        """Get a summary of all artifacts."""
        by_type: dict[str, int] = {}
        by_agent: dict[str, int] = {}
        by_stage: dict[str, int] = {}

        for a in self._artifacts.values():
            by_type[a.artifact_type] = by_type.get(a.artifact_type, 0) + 1
            by_agent[a.agent_name] = by_agent.get(a.agent_name, 0) + 1
            by_stage[a.stage] = by_stage.get(a.stage, 0) + 1

        return {
            "total": len(self._artifacts),
            "by_type": by_type,
            "by_agent": by_agent,
            "by_stage": by_stage,
        }
