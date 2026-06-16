from pydantic import BaseModel, Field


class MetricDefinition(BaseModel):
    code: str
    name: str
    domain: str
    description: str
    formula: str
    default_dataset: str
    dimensions: list[str] = Field(default_factory=list)
    synonyms: list[str] = Field(default_factory=list)


class DimensionDefinition(BaseModel):
    code: str
    name: str
    description: str
    synonyms: list[str] = Field(default_factory=list)


class DatasetDefinition(BaseModel):
    code: str
    name: str
    table: str
    description: str
    allowed_roles: list[str] = Field(default_factory=lambda: ["viewer", "engineer", "admin"])
    columns: list[str] = Field(default_factory=list)
    time_column: str = "date"


class SemanticMatch(BaseModel):
    metrics: list[MetricDefinition] = Field(default_factory=list)
    dimensions: list[DimensionDefinition] = Field(default_factory=list)
    datasets: list[DatasetDefinition] = Field(default_factory=list)

