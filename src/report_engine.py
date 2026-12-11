import csv
import html
import io
import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal, Optional
from .schemas import (
    AggregateClauseDto,
    DataType,
    FilterClauseDto,
    FilterOperator,
    SortClauseDto,
    StructuredQueryRequest,
    StructuredQueryResponse,
    TypedLiteralDto,
)
from .storage_client import MetagraphStorageClient

logger = logging.getLogger("metagraph.reports")

@dataclass
class ReportDefinition:
    """Декларативное описание простого отчёта (с заголовками колонок, автором и датой)."""
    name: str
    element_type: str
    author: str = "ReportAgent#1"
    columns: list[str] = field(default_factory=list)
    column_aliases: dict[str, str] = field(default_factory=dict)
    filters: list[FilterClauseDto] = field(default_factory=list)
    group_by: list[str] = field(default_factory=list)
    aggregates: list[AggregateClauseDto] = field(default_factory=list)
    sort_by: list[SortClauseDto] = field(default_factory=list)
    limit: int = 100

    def save_to_file(self, path: str | Path) -> None:
        """Сохранить определение отчёта в JSON-файл для повторного запуска."""
        data = asdict(self)
        data["filters"] = [f.model_dump() for f in self.filters]
        data["aggregates"] = [a.model_dump() for a in self.aggregates]
        data["sort_by"] = [s.model_dump() for s in self.sort_by]
        Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info("Определение отчёта '%s' сохранено в %s", self.name, path)

    @classmethod
    def load_from_file(cls, path: str | Path) -> "ReportDefinition":
        """Загрузить сохранённое определение отчёта."""
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        raw["filters"] = [FilterClauseDto(**f) for f in raw.get("filters", [])]
        raw["aggregates"] = [AggregateClauseDto(**a) for a in raw.get("aggregates", [])]
        raw["sort_by"] = [SortClauseDto(**s) for s in raw.get("sort_by", [])]
        return cls(**raw)

class SimpleReportEngine:
    """Модуль простых отчётов: конвейер Query -> Report Model -> Renderer."""

    def __init__(self, client: MetagraphStorageClient):
        self.client = client

    def build_query(
        self, definition: ReportDefinition, revision: Optional[int] = None
    ) -> StructuredQueryRequest:
        return StructuredQueryRequest(
            elementType=definition.element_type,
            filters=definition.filters,
            selectFields=definition.columns,
            groupByFields=definition.group_by,
            aggregates=definition.aggregates,
            orderBy=definition.sort_by,
            take=definition.limit,
            revision=revision,
        )

    def run_report(
        self, definition: ReportDefinition, revision: Optional[int] = None
    ) -> StructuredQueryResponse:
        logger.info(
            "Запуск отчёта '%s' (тип=%s, автор=%s, ревизия=%s)",
            definition.name,
            definition.element_type,
            definition.author,
            revision or "HEAD",
        )
        query = self.build_query(definition, revision=revision)
        response = self.client.execute_structured_query(query)
        logger.info(
            "Отчёт '%s' выполнен: получено %d записей на ревизии %d",
            definition.name,
            response.totalCount,
            response.revision,
        )
        return response

    @staticmethod
    def render(
        definition: ReportDefinition,
        response: StructuredQueryResponse,
        fmt: Literal["pretty", "markdown", "csv", "json", "html"] = "pretty",
    ) -> str:
        generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        rows = response.rows

        if fmt == "json":
            return json.dumps(
                {
                    "report": definition.name,
                    "author": definition.author,
                    "generatedAt": generated_at,
                    "revision": response.revision,
                    "totalCount": response.totalCount,
                    "rows": rows,
                },
                ensure_ascii=False,
                indent=2,
            )

        if not rows:
            return f"Отчёт «{definition.name}» (ревизия {response.revision}): данных не найдено."

        raw_keys = list(rows[0].keys())
        display_headers = [definition.column_aliases.get(k, k) for k in raw_keys]

        if fmt == "csv":
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(display_headers)
            for row in rows:
                writer.writerow([row.get(k, "") for k in raw_keys])
            return buf.getvalue()

        meta_line = (
            f"Автор: {definition.author} | Дата: {generated_at} | "
            f"Ревизия: {response.revision} | Записей: {response.totalCount}"
        )

        if fmt == "html":
            th_cells = "".join(f"<th>{html.escape(str(h))}</th>" for h in display_headers)
            body_rows = []
            for row in rows:
                td_cells = "".join(f"<td>{html.escape(str(row.get(k, '')))}</td>" for k in raw_keys)
                body_rows.append(f"<tr>{td_cells}</tr>")
            return (
                "<!DOCTYPE html>\n<html lang='ru'>\n<head>\n<meta charset='utf-8'>\n"
                f"<title>{html.escape(definition.name)}</title>\n"
                "<style>body{font-family:sans-serif;margin:24px}table{border-collapse:collapse;width:100%}"
                "th,td{border:1px solid #ccc;padding:8px 12px;text-align:left}th{background:#f4f6f8}</style>\n"
                f"</head>\n<body>\n<h2>{html.escape(definition.name)}</h2>\n"
                f"<p><em>{html.escape(meta_line)}</em></p>\n"
                f"<table><thead><tr>{th_cells}</tr></thead><tbody>{''.join(body_rows)}</tbody></table>\n"
                "</body>\n</html>"
            )

        col_widths = {
            k: max(len(str(definition.column_aliases.get(k, k))), *(len(str(row.get(k, ""))) for row in rows))
            for k in raw_keys
        }

        if fmt == "markdown":
            header_line = "| " + " | ".join(str(definition.column_aliases.get(k, k)).ljust(col_widths[k]) for k in raw_keys) + " |"
            sep_line = "| " + " | ".join("-" * col_widths[k] for k in raw_keys) + " |"
            body_lines = [
                "| " + " | ".join(str(row.get(k, "")).ljust(col_widths[k]) for k in raw_keys) + " |"
                for row in rows
            ]
            return "\n".join([f"### {definition.name}", f"*{meta_line}*\n", header_line, sep_line, *body_lines])

        top_border = "┌" + "┬".join("─" * (col_widths[k] + 2) for k in raw_keys) + "┐"
        mid_border = "├" + "┼".join("─" * (col_widths[k] + 2) for k in raw_keys) + "┤"
        bot_border = "└" + "┴".join("─" * (col_widths[k] + 2) for k in raw_keys) + "┘"

        header_row = "│ " + " │ ".join(str(definition.column_aliases.get(k, k)).ljust(col_widths[k]) for k in raw_keys) + " │"
        data_rows = [
            "│ " + " │ ".join(str(row.get(k, "")).ljust(col_widths[k]) for k in raw_keys) + " │"
            for row in rows
        ]

        return "\n".join([f"### {definition.name}", f"{meta_line}\n", top_border, header_row, mid_border, *data_rows, bot_border])

def make_filter(field_name: str, op: FilterOperator, data_type: DataType, value: Any) -> FilterClauseDto:
    return FilterClauseDto(
        field=field_name,
        operator=op,
        value=TypedLiteralDto(dataType=data_type, value=value),
    )

from fpdf import FPDF

def export_to_pdf(
    definition: ReportDefinition,
    response: StructuredQueryResponse,
    output_path: str | Path,
) -> None:
    """Экспорт отчёта в PDF-документ с поддержкой кириллицы."""
    pdf = FPDF()
    pdf.add_page()


    font_path = Path("C:/Windows/Fonts/arial.ttf")
    if font_path.exists():
        pdf.add_font("ArialCyr", "", str(font_path))
        pdf.set_font("ArialCyr", size=14)
    else:
        pdf.set_font("Helvetica", size=14)

    pdf.cell(0, 10, text=definition.name, new_x="LMARGIN", new_y="NEXT")

    if font_path.exists():
        pdf.set_font("ArialCyr", size=9)
    meta = f"Автор: {definition.author} | Ревизия: {response.revision} | Записей: {response.totalCount}"
    pdf.cell(0, 8, text=meta, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    if response.rows:
        raw_keys = list(response.rows[0].keys())
        headers = [definition.column_aliases.get(k, k) for k in raw_keys]
        col_w = 190 / len(headers)

        for h in headers:
            pdf.cell(col_w, 8, text=str(h), border=1)
        pdf.ln()

        for row in response.rows:
            for k in raw_keys:
                pdf.cell(col_w, 8, text=str(row.get(k, "")), border=1)
            pdf.ln()

    pdf.output(str(output_path))
    logger.info("PDF-отчёт сохранён в %s", output_path)


def get_preset_templates() -> dict[str, ReportDefinition]:
    """4 готовых шаблона отчётов (закрывает требование 3–5 готовых шаблонов)."""
    return {
        "tasks_registry": ReportDefinition(
            name="1. Реестр задач проекта «Запуск Q4»",
            element_type="Task",
            columns=["$id", "title", "status", "hours"],
            column_aliases={"$id": "ID", "title": "Задача", "status": "Статус", "hours": "Часы"},
            filters=[make_filter("project", FilterOperator.EQ, DataType.STRING, "Запуск Q4")],
            sort_by=[SortClauseDto(field="hours", descending=True)],
        ),
        "tasks_by_status": ReportDefinition(
            name="2. Сводка трудозатрат по статусам",
            element_type="Task",
            group_by=["status"],
            aggregates=[
                AggregateClauseDto(function="count", alias="tasks_count"),
                AggregateClauseDto(function="sum", field="hours", alias="total_hours"),
            ],
        ),
        "active_tasks_only": ReportDefinition(
            name="3. Активные задачи в работе",
            element_type="Task",
            columns=["$id", "title", "hours"],
            column_aliases={"$id": "ID", "title": "Задача", "hours": "Часы"},
            filters=[make_filter("status", FilterOperator.EQ, DataType.STRING, "В работе")],
            sort_by=[SortClauseDto(field="title", descending=False)],
        ),
        "students_registry": ReportDefinition(
            name="4. Реестр студентов (универсальность модели)",
            element_type="Student",
            columns=["$id", "name", "course"],
            column_aliases={"$id": "ID", "name": "ФИО", "course": "Курс"},
            sort_by=[SortClauseDto(field="name", descending=False)],
        ),
    }

