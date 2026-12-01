"""Abstract AI service interfaces allowing swappable production ML models."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Protocol, Sequence, Tuple
import numpy as np


@dataclass
class SimilarityMatch:
    source_index: int
    target_index: int
    similarity: float
    shared_concepts: List[str]
    explanation: str


@dataclass
class GeneratedHypothesisDraft:
    hypothesis_title: str
    hypothesis_description: str
    root_cause_category: str
    confidence_score: float
    confidence_label: str
    confidence_interpretation: str
    supporting_evidence: List[Tuple[str, OptionalStr, str]]
    contradictory_evidence: List[Tuple[str, OptionalStr, str]]
    missing_evidence: List[Tuple[str, OptionalStr, str]]
    suggested_verification_steps: List[str]


OptionalStr = str | None


class TextEmbedder(Protocol):
    """Generates dense or sparse vector representations for multilingual text."""

    model_version: str

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        ...


class DuplicateDetector(Protocol):
    """Identifies duplicate and near-duplicate grievance submissions."""

    def find_near_duplicates(
        self, texts: Sequence[str], threshold: float = 0.78
    ) -> List[SimilarityMatch]:
        ...
