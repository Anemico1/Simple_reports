from src.agent_tools import ReportAgentToolkit
from src.report_engine import ReportDefinition, SimpleReportEngine, make_filter
from src.schemas import DataType, FilterOperator
from src.storage_client import MetagraphStorageClient

def test_build_structured_query_with_filter():
    client = MetagraphStorageClient(mock_mode=True)
    engine = SimpleReportEngine(client)
    definition = ReportDefinition(
        name="Тест фильтра",
        element_type="Task",
        columns=["$id", "title"],
        filters=[make_filter("status", FilterOperator.EQ, DataType.STRING, "В работе")],
    )
    query = engine.build_query(definition, revision=6)
    assert query.elementType == "Task"
    assert query.revision == 6
    assert query.filters[0].value.value == "В работе"

def test_render_formats():
    client = MetagraphStorageClient(mock_mode=True)
    toolkit = ReportAgentToolkit(client)
    csv_out = toolkit.generate_tabular_report(
        title="Экспорт", element_type="Task", columns=["$id", "title"], fmt="csv"
    )
    assert "$id,title" in csv_out
    assert "Atom#101" in csv_out

def test_agent_proposal_safety():
    client = MetagraphStorageClient(mock_mode=True)
    toolkit = ReportAgentToolkit(client)
    prop = toolkit.propose_save_report_snapshot("Тестовый отчёт", "| a | b |")
    assert prop["status"] == "Pending"
    assert prop["baseRevision"] == 6
    assert prop["operations"][0]["operationType"] == "CreateElement"

from src.report_engine import get_preset_templates
def test_preset_templates_count():
    templates = get_preset_templates()
    assert 3 <= len(templates) <= 5