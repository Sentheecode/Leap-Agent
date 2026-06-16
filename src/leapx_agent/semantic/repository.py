from pathlib import Path
from typing import Any

import yaml

from leapx_agent.semantic.models import (
    DatasetDefinition,
    DimensionDefinition,
    MetricDefinition,
    SemanticMatch,
)


class SemanticRepository:
    def __init__(
        self,
        metrics: list[MetricDefinition],
        dimensions: list[DimensionDefinition],
        datasets: list[DatasetDefinition],
    ) -> None:
        self.metrics = metrics
        self.dimensions = dimensions
        self.datasets = datasets
        self.dataset_by_code = {dataset.code: dataset for dataset in datasets}
        self.dataset_by_table = {dataset.table.lower(): dataset for dataset in datasets}

    @classmethod
    def load(cls, directory: Path) -> "SemanticRepository":
        metrics = [
            MetricDefinition(**item)
            for item in _load_yaml_list(directory / "metrics.yaml", key="metrics")
        ]
        dimensions = [
            DimensionDefinition(**item)
            for item in _load_yaml_list(directory / "dimensions.yaml", key="dimensions")
        ]
        datasets = [
            DatasetDefinition(**item)
            for item in _load_yaml_list(directory / "datasets.yaml", key="datasets")
        ]
        return cls(metrics=metrics, dimensions=dimensions, datasets=datasets)

    def match(self, question: str) -> SemanticMatch:
        text = question.lower()
        metrics = [
            metric
            for metric in self.metrics
            if _contains_any(text, [metric.name, metric.code, *metric.synonyms])
        ]
        dimensions = [
            dimension
            for dimension in self.dimensions
            if _contains_any(text, [dimension.name, dimension.code, *dimension.synonyms])
        ]
        dataset_codes = {metric.default_dataset for metric in metrics}
        datasets = [self.dataset_by_code[code] for code in dataset_codes if code in self.dataset_by_code]
        if not datasets and self.datasets:
            datasets = [self.datasets[0]]
        return SemanticMatch(metrics=metrics, dimensions=dimensions, datasets=datasets)

    def allowed_tables(self) -> set[str]:
        return {dataset.table.lower() for dataset in self.datasets}

    def dataset_for_table(self, table: str) -> DatasetDefinition | None:
        return self.dataset_by_table.get(table.lower())


def _load_yaml_list(path: Path, key: str) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    values = data.get(key, [])
    if not isinstance(values, list):
        raise ValueError(f"{path} must contain a list under {key}")
    return values


def _contains_any(text: str, candidates: list[str]) -> bool:
    return any(candidate and candidate.lower() in text for candidate in candidates)

