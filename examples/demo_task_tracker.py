import logging
from pathlib import Path
from src.agent_tools import ReportAgentToolkit
from src.report_engine import ReportDefinition, SimpleReportEngine, export_to_pdf, make_filter
from src.schemas import DataType, FilterOperator, SortClauseDto
from src.storage_client import MetagraphStorageClient


logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logging.getLogger("fontTools").setLevel(logging.WARNING)
def main() -> None:
    out_dir = Path("output")
    out_dir.mkdir(exist_ok=True)

    client = MetagraphStorageClient(base_url="http://localhost:5080", mock_mode=True)
    engine = SimpleReportEngine(client)
    toolkit = ReportAgentToolkit(client=client, agent_id="ReportAgent#1")


    tasks_def = ReportDefinition(
        name="Реестр задач проекта «Запуск Q4»",
        element_type="Task",
        author="Иванов И.И. (ReportAgent#1)",
        columns=["$id", "title", "status", "hours"],
        column_aliases={
            "$id": "ID элемента",
            "title": "Название задачи",
            "status": "Текущий статус",
            "hours": "Трудозатраты (ч)",
        },
        filters=[make_filter("project", FilterOperator.EQ, DataType.STRING, "Запуск Q4")],
        sort_by=[SortClauseDto(field="hours", descending=True)],
    )


    template_path = out_dir / "tasks_report_template.json"
    tasks_def.save_to_file(template_path)
    loaded_def = ReportDefinition.load_from_file(template_path)


    response = engine.run_report(loaded_def, revision=6)
    print("\n" + engine.render(loaded_def, response, fmt="pretty"))

    (out_dir / "report_tasks.csv").write_text(
        engine.render(loaded_def, response, fmt="csv"), encoding="utf-8-sig"
    )
    export_to_pdf(loaded_def, response, out_dir / "report_tasks.pdf")
    (out_dir / "report_tasks.html").write_text(
        engine.render(loaded_def, response, fmt="html"), encoding="utf-8"
    )
    print(f"\n[OK] Файлы экспорта сохранены в папку: {out_dir.resolve()}")

   
    print("\n" + "=" * 60 + "\n")
    summary_md = toolkit.generate_summary_report(
        title="Сводка трудозатрат по статусам",
        element_type="Task",
        group_by_field="status",
        metric_field="hours",
    )
    print(summary_md)

    proposal = toolkit.propose_save_report_snapshot(
        report_title="Сводка трудозатрат по статусам",
        rendered_markdown=summary_md,
    )
    print("\nСоздан Proposal для согласования:", proposal["proposalId"], "| Статус:", proposal["status"])

if __name__ == "__main__":
    main()
