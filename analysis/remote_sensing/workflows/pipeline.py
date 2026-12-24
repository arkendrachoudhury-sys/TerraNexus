from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ProcessingStep:
    name: str
    operation: Callable[[Any], Any]
    parameters: Mapping[str, Any]


@dataclass(frozen=True)
class PipelineResult:
    output: Any
    completed_steps: tuple[dict[str, Any], ...]


def run_pipeline(initial_input: Any, steps: Sequence[ProcessingStep]) -> PipelineResult:
    """Run local steps in order and return parameters for caller-owned provenance."""
    value = initial_input
    records: list[dict[str, Any]] = []
    for step in steps:
        if not step.name.strip():
            raise ValueError("Every processing step must have a non-empty name.")
        value = step.operation(value)
        records.append({"name": step.name, "parameters": dict(step.parameters)})
    return PipelineResult(output=value, completed_steps=tuple(records))
