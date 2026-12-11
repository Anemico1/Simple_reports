from typing import Any, Optional
from .report_engine import ReportDefinition, SimpleReportEngine, make_filter
from .schemas import (
    AggregateClauseDto,
    CreateProposalRequest,
    DataType,
    FilterOperator,
    ProposalOperationDto,
    SortClauseDto,
)
from .storage_client import MetagraphStorageClient

class ReportAgentToolkit:
    """Набор инструментов, вызываемых ИИ-агентом для аналитики и отчётности"""

    def __init__(self, client: MetagraphStorageClient, agent_id: str = "ReportAgent#1"):
        self.client = client
        self.engine = SimpleReportEngine(client)
        self.agent_id = agent_id

    def generate_tabular_report(
        self,
        title: str,
        element_type: str,
        columns: list[str],
        filter_field: Optional[str] = None,
        filter_value: Optional[str] = None,
        revision: Optional[int] = None,
        fmt: str = "pretty",
    ) -> str:
        """Инструмент 1: Сформировать табличный отчёт по элементам метаграфа"""
        filters = []
        if filter_field and filter_value is not None:
            filters.append(make_filter(filter_field, FilterOperator.EQ, DataType.STRING, filter_value))

        definition = ReportDefinition(
            name=title,
            element_type=element_type,
            columns=columns,
            filters=filters,
            sort_by=[SortClauseDto(field=columns[0])] if columns else [],
        )
        response = self.engine.run_report(definition, revision=revision)
        return self.engine.render(definition, response, fmt=fmt) 

    def generate_summary_report(
        self,
        title: str,
        element_type: str,
        group_by_field: str,
        metric_field: str,
        revision: Optional[int] = None,
        fmt: str = "pretty",
    ) -> str:
        """Инструмент 2: Сформировать сводный отчёт"""
        definition = ReportDefinition(
            name=title,
            element_type=element_type,
            group_by=[group_by_field],
            aggregates=[
                AggregateClauseDto(function="count", alias="tasks_count"),
                AggregateClauseDto(function="sum", field=metric_field, alias=f"total_{metric_field}"),
            ],
        )
        response = self.engine.run_report(definition, revision=revision)
        return self.engine.render(definition, response, fmt=fmt)  

    def propose_save_report_snapshot(
        self,
        report_title: str,
        rendered_markdown: str,
        session_id: str = "session-default",
    ) -> dict[str, Any]:
        """Инструмент 3: Безопасное сохранение результата отчёта в метаграф"""
        head_rev = self.client.get_head_revision()
        proposal = CreateProposalRequest(
            agentId=self.agent_id,
            sessionId=session_id,
            baseRevision=head_rev,
            reason=f"Сохранение снимка отчёта: {report_title}",
            operations=[
                ProposalOperationDto(
                    operationType="CreateElement",
                    payload={
                        "type": "ReportSnapshot",
                        "attributes": {
                            "title": {"dataType": "string", "value": report_title},
                            "content": {"dataType": "string", "value": rendered_markdown},
                            "sourceRevision": {"dataType": "int64", "value": head_rev},
                        },
                    },
                )
            ],
        )
        return self.client.create_proposal(proposal)
