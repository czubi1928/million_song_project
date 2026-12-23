"""Validation tests for the million_song_dag Airflow DAG."""

from pathlib import Path

import pytest
from airflow.models.dagbag import DagBag
from airflow.timetables.base import TimeRestriction

DAG_FILE = Path(__file__).resolve().parent.parent / "million_song_dag.py"
DAG_ID = "million_song_dag"

EXPECTED_TASK_ORDER = [
    "create_buckets",
    "extract_datasets",
    "transform_raw_files_to_parquet",
    "prepare_dbt_environment",
    "create_dim_artists_table",
    "create_dim_songs_table",
    "create_dim_users_table",
    "create_fact_plays_table",
    "test_data_quality",
    "create_dbt_docs",
]

EXPECTED_DBT_COMMANDS = {
    "prepare_dbt_environment": "dbt deps",
    "create_dim_artists_table": "dbt run --select dim_artists",
    "create_dim_songs_table": "dbt run --select dim_songs",
    "create_dim_users_table": "dbt run --select dim_users",
    "create_fact_plays_table": "dbt run --select fact_plays",
    "test_data_quality": "dbt test",
    "create_dbt_docs": "dbt docs generate",
}


@pytest.fixture(scope="module")
def dag_bag():
    """Load the DAG file the same way the Airflow DAG processor does."""
    return DagBag(dag_folder=str(DAG_FILE), include_examples=False)


@pytest.fixture(scope="module")
def dag(dag_bag):
    """Return the loaded DAG."""
    assert dag_bag.import_errors == {}
    return dag_bag.dags[DAG_ID]


def test_dag_file_has_no_import_errors(dag_bag):
    """The file must parse and define exactly one DAG."""
    assert dag_bag.import_errors == {}
    assert list(dag_bag.dags) == [DAG_ID]


def test_dag_structure(dag):
    """The pipeline is one linear chain in the documented order."""
    assert [task.task_id for task in dag.topological_sort()] == EXPECTED_TASK_ORDER

    dependencies = {task.task_id: task.downstream_task_ids for task in dag.tasks}
    expected = {task_id: {next_id} for task_id, next_id in zip(EXPECTED_TASK_ORDER, EXPECTED_TASK_ORDER[1:])}
    expected[EXPECTED_TASK_ORDER[-1]] = set()
    assert dependencies == expected


def test_dag_runs_once_without_backfill(dag):
    """The source data is static, so the DAG runs once and never backfills."""
    assert dag.timetable.summary == "@once"
    assert dag.catchup is False
    assert dag.is_paused_upon_creation is False


def test_first_run_is_scheduled_automatically(dag):
    """An "@once" DAG without a start date would never start by itself."""
    restriction = TimeRestriction(earliest=dag.start_date, latest=dag.end_date, catchup=dag.catchup)
    first_run = dag.timetable.next_dagrun_info(last_automated_data_interval=None, restriction=restriction)
    assert first_run is not None


@pytest.mark.parametrize("task_id, command", EXPECTED_DBT_COMMANDS.items())
def test_dbt_tasks_build_the_right_command(dag, task_id, command):
    """Each dbt task runs its own dbt command against the project and profile from config."""
    import config

    assert dag.get_task(task_id).python_callable() == f"{command} {config.DBT_PART_COMMAND}"


@pytest.mark.parametrize(
    "task_id", [task_id for task_id in EXPECTED_DBT_COMMANDS if task_id != "prepare_dbt_environment"]
)
def test_dbt_tasks_are_retried(dag, task_id):
    """Every task that works on the DuckDB file has three retries."""
    assert dag.get_task(task_id).retries == 3


def test_every_selected_dbt_model_exists(dag):
    """A renamed or removed dbt model must not leave a task that selects nothing."""
    models_dir = DAG_FILE.parents[4] / "dbt" / "models"
    models = {path.stem for path in models_dir.rglob("*.sql")}
    selected = {command.split("--select ")[1] for command in EXPECTED_DBT_COMMANDS.values() if "--select" in command}
    assert selected == models
