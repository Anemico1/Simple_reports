from typing import Any, Optional
import httpx
from .schemas import (
    CreateProposalRequest,
    StructuredQueryRequest,
    StructuredQueryResponse,
)


class MetagraphStorageClient:
    """HTTP-клиент для Metagraph Central Storage API."""

    def __init__(self, base_url: str = "http://localhost:5080", mock_mode: bool = False):
        self.base_url = base_url.rstrip("/")
        self.mock_mode = mock_mode
        self._client = httpx.Client(base_url=self.base_url, timeout=10.0)

    def get_head_revision(self) -> int:
        if self.mock_mode:
            return 6
        resp = self._client.get("/api/v1/revisions/head")
        resp.raise_for_status()
        return resp.json()["revision"]

    def execute_structured_query(self, query: StructuredQueryRequest) -> StructuredQueryResponse:
        if self.mock_mode:
            return self._mock_query(query)

        resp = self._client.post(
            "/api/v1/query/structured",
            json=query.model_dump(exclude_none=True),
        )
        resp.raise_for_status()
        return StructuredQueryResponse(**resp.json())

    def create_proposal(self, proposal: CreateProposalRequest) -> dict[str, Any]:
        if self.mock_mode:
            return {
                "proposalId": "prop-2026-001",
                "status": "Pending",
                "baseRevision": proposal.baseRevision,
                "agentId": proposal.agentId,
                "reason": proposal.reason,
                "operations": [op.model_dump() for op in proposal.operations],
            }

        resp = self._client.post(
            "/api/v1/proposals",
            json=proposal.model_dump(exclude_none=True),
        )
        resp.raise_for_status()
        return resp.json()

    def _mock_query(self, query: StructuredQueryRequest) -> StructuredQueryResponse:
        """Локальная имитация ответа хранилища с поддержкой сортировки."""
        rev = query.revision or 6
        if query.groupByFields:
            rows = [
                {"status": "В работе", "tasks_count": 1, "total_hours": 6},
                {"status": "Готова", "tasks_count": 1, "total_hours": 4},
            ]
            return StructuredQueryResponse(
                revision=rev,
                totalCount=len(rows),
                rows=rows,
                columnTypes={"status": "string", "tasks_count": "int64", "total_hours": "int64"},
            )

        rows = [
            {"$id": "Atom#102", "title": "Проверить API", "status": "Готова", "hours": 4},
            {"$id": "Atom#101", "title": "Написать отчет", "status": "В работе", "hours": 6},
        ]

        for sort_clause in reversed(query.orderBy):
            rows.sort(
                key=lambda r: r.get(sort_clause.field, ""),
                reverse=sort_clause.descending,
            )

        return StructuredQueryResponse(
            revision=rev,
            totalCount=len(rows),
            rows=rows,
            columnTypes={"$id": "string", "title": "string", "status": "string", "hours": "int64"},
        )
    
    def health_check(self) -> dict[str, Any]:
        """Проверка доступности центрального хранилища (/health)."""
        if self.mock_mode:
            return {"status": "Healthy", "mode": "mock"}
        resp = self._client.get("/health")
        resp.raise_for_status()
        return resp.json()   
