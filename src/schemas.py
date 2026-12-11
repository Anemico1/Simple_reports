from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field


class DataType(str, Enum):
    BOOL = "bool"
    INT64 = "int64"
    DECIMAL = "decimal"
    FLOAT64 = "float64"
    STRING = "string"
    BYTES = "bytes"
    DATETIME = "dateTime"
    DATE = "date"
    TIME = "time"
    DURATION = "duration"
    GUID = "guid"
    GEP_REF = "gepRef"


class TypedLiteralDto(BaseModel):
    dataType: DataType
    value: Any


class FilterOperator(str, Enum):
    EQ = "eq"
    NEQ = "neq"
    GT = "gt"
    GTE = "gte"
    LT = "lt"
    LTE = "lte"
    STARTS_WITH = "startsWith"
    CONTAINS = "contains"
    IN = "in"


class FilterClauseDto(BaseModel):
    field: str
    operator: FilterOperator
    value: TypedLiteralDto


class TraversalStepDto(BaseModel):
    direction: str  
    linkKind: str
    targetType: Optional[str] = None
    maxDepth: int = 1


class SortClauseDto(BaseModel):
    field: str
    descending: bool = False


class AggregateClauseDto(BaseModel):
    function: str  
    field: Optional[str] = None
    alias: str


class StructuredQueryRequest(BaseModel):
    elementType: Optional[str] = None
    filters: list[FilterClauseDto] = Field(default_factory=list)
    traversals: list[TraversalStepDto] = Field(default_factory=list)
    selectFields: list[str] = Field(default_factory=list)
    groupByFields: list[str] = Field(default_factory=list)
    aggregates: list[AggregateClauseDto] = Field(default_factory=list)
    orderBy: list[SortClauseDto] = Field(default_factory=list)
    skip: int = 0
    take: int = 100
    revision: Optional[int] = None


class StructuredQueryResponse(BaseModel):
    revision: int
    totalCount: int
    elements: list[dict[str, Any]] = Field(default_factory=list)
    rows: list[dict[str, Any]] = Field(default_factory=list)
    columnTypes: dict[str, str] = Field(default_factory=dict)


class ProposalOperationDto(BaseModel):
    operationType: str  
    targetId: Optional[str] = None
    payload: dict[str, Any] = Field(default_factory=dict)


class CreateProposalRequest(BaseModel):
    agentId: str
    sessionId: Optional[str] = None
    baseRevision: int
    reason: str
    operations: list[ProposalOperationDto]