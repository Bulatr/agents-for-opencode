"""Short-term memory for agent context management."""

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class MemoryEntry:
    """A single entry in short-term memory."""
    content: str
    category: str
    timestamp: float = field(default_factory=time.time)
    priority: float = 1.0
    expires_at: Optional[float] = None
    access_count: int = 0

    @property
    def is_expired(self) -> bool:
        if self.expires_at is None:
            return False
        return time.time() > self.expires_at

    @property
    def age(self) -> float:
        return time.time() - self.timestamp


@dataclass
class AgentMemory:
    """Short-term memory buffer for a single agent."""
    agent_name: str
    max_entries: int = 50
    default_ttl_seconds: Optional[float] = 3600.0

    _entries: deque[MemoryEntry] = field(default_factory=deque, repr=False)
    _categories: dict[str, list[MemoryEntry]] = field(default_factory=lambda: {})

    def add(self, content: str, category: str = "general", priority: float = 1.0, ttl_seconds: Optional[float] = None) -> MemoryEntry:
        """Add a new memory entry."""
        ttl = ttl_seconds if ttl_seconds is not None else self.default_ttl_seconds
        entry = MemoryEntry(
            content=content,
            category=category,
            priority=priority,
            expires_at=time.time() + ttl if ttl else None,
        )
        self._entries.append(entry)
        if category not in self._categories:
            self._categories[category] = []
        self._categories[category].append(entry)

        self._evict_if_needed()
        return entry

    def retrieve(self, category: Optional[str] = None, top_n: int = 10, min_priority: float = 0.0) -> list[MemoryEntry]:
        """Retrieve memory entries, optionally filtered by category and priority."""
        self._purge_expired()

        if category:
            entries = self._categories.get(category, [])
        else:
            entries = list(self._entries)

        entries = [e for e in entries if e.priority >= min_priority]
        entries.sort(key=lambda e: (e.priority, -e.timestamp))

        for entry in entries[:top_n]:
            entry.access_count += 1

        return entries[:top_n]

    def retrieve_recent(self, seconds: float = 60.0, top_n: int = 10) -> list[MemoryEntry]:
        """Retrieve entries added within the last N seconds."""
        cutoff = time.time() - seconds
        entries = [e for e in self._entries if e.timestamp >= cutoff]
        entries.sort(key=lambda e: -e.timestamp)
        return entries[:top_n]

    def remove(self, entry: MemoryEntry) -> bool:
        """Remove a specific entry."""
        if entry in self._entries:
            self._entries.remove(entry)
            if entry.category in self._categories:
                self._categories[entry.category].remove(entry)
            return True
        return False

    def clear(self) -> None:
        """Clear all memory entries."""
        self._entries.clear()
        self._categories.clear()

    def clear_category(self, category: str) -> int:
        """Clear all entries in a category. Returns count of removed entries."""
        count = len(self._categories.get(category, []))
        self._entries = deque(e for e in self._entries if e.category != category)
        self._categories.pop(category, None)
        return count

    def size(self) -> int:
        return len(self._entries)

    def category_count(self) -> dict[str, int]:
        return {cat: len(entries) for cat, entries in self._categories.items()}

    def _purge_expired(self) -> None:
        expired = [e for e in self._entries if e.is_expired]
        for e in expired:
            self._entries.remove(e)
            if e.category in self._categories:
                if e in self._categories[e.category]:
                    self._categories[e.category].remove(e)

    def _evict_if_needed(self) -> None:
        while len(self._entries) > self.max_entries:
            oldest = self._entries.popleft()
            if oldest.category in self._categories:
                if oldest in self._categories[oldest.category]:
                    self._categories[oldest.category].remove(oldest)


class ConversationMemory:
    """Manages conversation history across multiple agents."""

    def __init__(self, max_turns: int = 100):
        self._turns: deque[dict] = deque(maxlen=max_turns)
        self._max_turns = max_turns

    def add_turn(self, agent_name: str, role: str, content: str, metadata: Optional[dict] = None) -> None:
        """Add a conversation turn."""
        self._turns.append({
            "agent": agent_name,
            "role": role,
            "content": content,
            "metadata": metadata or {},
            "timestamp": time.time(),
        })

    def get_history(self, last_n: Optional[int] = None, agent: Optional[str] = None) -> list[dict]:
        """Get conversation history, optionally filtered by agent."""
        turns = list(self._turns)
        if agent:
            turns = [t for t in turns if t["agent"] == agent]
        if last_n:
            turns = turns[-last_n:]
        return turns

    def get_last_turn(self, agent: Optional[str] = None) -> Optional[dict]:
        """Get the most recent turn."""
        turns = self.get_history(agent=agent)
        return turns[-1] if turns else None

    def clear(self) -> None:
        self._turns.clear()

    @property
    def turn_count(self) -> int:
        return len(self._turns)
