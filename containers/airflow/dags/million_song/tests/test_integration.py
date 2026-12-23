"""Integration tests that run the pipeline code against a real MinIO server.

They need MINIO_ENDPOINT, MINIO_LOGIN and MINIO_PASSWORD to point to a running server.
The Million Song archives are replaced with small ones that have the same layout.
"""

import io
import threading
import uuid
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import boto3
import pandas as pd
import pytest
from botocore.exceptions import ClientError

import config
import million_song_dag as dag_module
from utils.s3_utility import (
    count_files_in_bucket,
    create_bucket,
    create_client,
    find_files_in_bucket,
    upload_file_to_bucket,
)

from .sample_data import PLAYS, SONG_ARCHIVE, SONGS, write_archives

pytestmark = [pytest.mark.integration, pytest.mark.s3]

TASKS = ("create_buckets", "extract_datasets", "transform_raw_files_to_parquet")


def _object_versions(client, bucket: str) -> dict:
    """Return the modification time of every object, to detect rewrites."""
    return {obj["Key"]: obj["LastModified"] for obj in client.list_objects_v2(Bucket=bucket).get("Contents", [])}


def _read_parquet(client, bucket: str, key: str) -> pd.DataFrame:
    return pd.read_parquet(io.BytesIO(client.get_object(Bucket=bucket, Key=key)["Body"].read()))


@pytest.fixture
def client():
    """S3 client created by the project code from the environment."""
    return create_client()


@pytest.fixture
def buckets(client):
    """Unique bucket names for one test, removed afterwards."""
    prefix = f"test-{uuid.uuid4().hex[:12]}"
    names = (f"{prefix}-raw", f"{prefix}-staging")
    yield names
    existing = {bucket["Name"] for bucket in client.list_buckets()["Buckets"]}
    for name in existing.intersection(names):
        for key in _object_versions(client, name):
            client.delete_object(Bucket=name, Key=key)
        client.delete_bucket(Bucket=name)


@pytest.fixture
def archive_server(tmp_path):
    """Serve a song archive and a user archive over HTTP and record the requested paths."""
    folder = tmp_path / "archives"
    write_archives(folder)
    requested = []

    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, format, *args):
            requested.append(self.path)

    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(folder)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}", requested
    server.shutdown()
    server.server_close()


@pytest.fixture
def run_task(monkeypatch, tmp_path, buckets, archive_server):
    """Run a task of the real DAG with test buckets, test archives and a temporary directory."""
    base_url, _ = archive_server
    monkeypatch.setattr(dag_module, "raw_bucket_name", buckets[0])
    monkeypatch.setattr(dag_module, "staging_bucket_name", buckets[1])
    monkeypatch.setattr(dag_module, "temp_data_dir", tmp_path / "temp")
    monkeypatch.setattr(
        dag_module,
        "datasets",
        {name: f"{base_url}/{url.rsplit('/', 1)[1]}" for name, url in config.DATASETS_TO_DOWNLOAD.items()},
    )
    dag = dag_module.million_song_dag()
    return lambda task_id: dag.get_task(task_id).python_callable()


def test_pipeline_from_archives_to_parquet(client, buckets, run_task, tmp_path):
    """Archives are downloaded, unpacked into the raw bucket and converted to Parquet."""
    raw, staging = buckets
    for task_id in TASKS:
        run_task(task_id)

    song_keys, user_keys = find_files_in_bucket(client, raw)
    assert sorted(song_keys) == [f"song_dataset/song_{i}.h5" for i in range(len(SONGS))]
    assert user_keys == ["user_dataset/train_triplets.txt"]
    assert not (tmp_path / "temp").exists()

    songs = pd.concat(_read_parquet(client, staging, f"song_dataset/song_{i}.parquet") for i in range(len(SONGS)))
    assert songs["song_id"].tolist() == [song["metadata"][0] for song in SONGS]
    assert songs["name"].tolist() == [song["metadata"][4] for song in SONGS]
    assert songs["year"].tolist() == [song["year"] for song in SONGS]
    assert {"location", "latitude", "longitude", "duration", "tempo"} <= set(songs.columns)

    plays = _read_parquet(client, staging, "user_dataset/train_triplets_chunk_0.parquet")
    assert list(plays.itertuples(index=False, name=None)) == PLAYS


def test_second_run_downloads_and_rewrites_nothing(client, buckets, run_task, archive_server):
    """Running the tasks again keeps every object and does not download the archives again."""
    for task_id in TASKS:
        run_task(task_id)
    before = [_object_versions(client, bucket) for bucket in buckets]
    requests_before = len(archive_server[1])

    for task_id in TASKS:
        run_task(task_id)

    assert [_object_versions(client, bucket) for bucket in buckets] == before
    assert len(archive_server[1]) == requests_before


def test_transform_completes_a_partial_run(client, buckets, run_task):
    """If an earlier run stopped after the first song, the rerun adds the rest and the user data."""
    raw, staging = buckets
    for task_id in TASKS:
        run_task(task_id)
    complete = set(_object_versions(client, staging))
    for key in complete - {"song_dataset/song_0.parquet"}:
        client.delete_object(Bucket=staging, Key=key)

    run_task("transform_raw_files_to_parquet")

    assert set(_object_versions(client, staging)) == complete


def test_extract_completes_an_interrupted_upload(client, buckets, run_task, monkeypatch):
    """If uploading stops after the first file, the next run uploads the missing files."""
    raw, _ = buckets
    run_task("create_buckets")
    uploaded = []

    def upload_then_fail(client, bucket, file_path, object_path):
        if uploaded:
            raise ConnectionError("connection lost")
        upload_file_to_bucket(client, bucket, file_path, object_path)
        uploaded.append(object_path)

    with monkeypatch.context() as patch:
        patch.setattr(dag_module, "upload_file_to_bucket", upload_then_fail)
        with pytest.raises(ConnectionError):
            run_task("extract_datasets")
    assert uploaded[0] in _object_versions(client, raw)

    run_task("extract_datasets")

    expected = {f"song_dataset/song_{i}.h5" for i in range(len(SONGS))} | {"user_dataset/train_triplets.txt"}
    assert set(_object_versions(client, raw)) == expected


def test_extract_ignores_a_partial_download(client, buckets, run_task, tmp_path):
    """A truncated archive left by an interrupted download is downloaded again."""
    run_task("create_buckets")
    leftover = tmp_path / "temp" / "song_dataset" / SONG_ARCHIVE
    leftover.parent.mkdir(parents=True)
    leftover.write_bytes(b"partial")

    run_task("extract_datasets")

    assert count_files_in_bucket(client, buckets[0], "song_dataset") == len(SONGS)


def test_create_bucket_twice(client, buckets):
    """Creating a bucket that already exists is not an error."""
    create_bucket(client, buckets[0])
    create_bucket(client, buckets[0])
    assert count_files_in_bucket(client, buckets[0], "song_dataset") == 0


def test_upload_reports_access_errors(client, buckets, tmp_path):
    """An upload with wrong credentials must fail instead of being skipped silently."""
    create_bucket(client, buckets[0])
    source = tmp_path / "file.txt"
    source.write_text("content")
    intruder = boto3.client(
        "s3",
        endpoint_url=config.MINIO_ENDPOINT,
        aws_access_key_id="wrong-user",
        aws_secret_access_key="wrong-password",
    )

    with pytest.raises(ClientError):
        upload_file_to_bucket(intruder, buckets[0], str(source), "data/file.txt")
    assert count_files_in_bucket(client, buckets[0], "data") == 0
