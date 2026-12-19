"""Shared task model used by the parser, CLI, GUI, and executor."""

from dataclasses import dataclass, field
from typing import Dict, Optional


@dataclass
class Task:
    tool_id: str
    params: Dict = field(default_factory=dict)
    raw_text: str = ""
    confidence: float = 1.0
    source: str = "rule"
    # Key into the executor's files mapping. This lets one batch run the
    # same tool over many different files in parallel.
    file_key: Optional[str] = None
