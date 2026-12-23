"""Integration tests that run the pipeline code against a real MinIO server.

They need MINIO_ENDPOINT, MINIO_LOGIN and MINIO_PASSWORD to point to a running server.
The Million Song archives are replaced with small ones that have the same layout.
"""

import io
import tarfile
import threading
import uuid
import zipfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import boto3
import h5py
import numpy as np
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

pytestmark = [pytest.mark.integration, pytest.mark.s3]

SONGS = [
    {"song_id": b"SOAAA", "title": b"First", "artist_id": b"AR1", "artist_name": b"Artist One", "year": 1999},
    {"song_id": b"SOBBB", "title": b"Second", "artist_id": b"AR2", "artist_name": b"Artist Two", "year": 2005},
]
PLAYS = [("user1", "SOAAA", 3), ("user1", "SOBBB", 1), ("user2", "SOAAA", 7)]


def _song_file(song: dict) -> bytes:
    """Build an HDF5 file with the three compound datasets the pipeline reads."""
    buffer = io.BytesIO()
    with h5py.File(buffer, "w") as h5_file:
        h5_file["/analysis/songs"] = np.array(
            [(210.5, 120.0, 5, 1, -7.5)],
            dtype=[("duration", "f8"), ("tempo", "f8"), ("key", "i4"), ("mode", "i4"), ("loudness", "f8")],
        )
        h5_file["/metadata/songs"] = np.array(
            [(song["song_id"], song["title"], song["artist_id"], song["artist_name"], b"Warsaw", 52.2, 21.0)],
            dtype=[
                ("song_id", "S32"),
                ("title", "S64"),
                ("artist_id", "S32"),
                ("artist_name", "S64"),
                ("artist_location", "S64"),
                ("artist_latitude", "f8"),
                ("artist_longitude", "f8"),
            ],
        )
        h5_file["/musicbrainz/songs"] = np.array([(song["year"],)], dtype=[("year", "i4")])
    return buffer.getvalue()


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
    folder.mkdir()
    with tarfile.open(folder / "millionsongsubset.tar.gz", "w:gz") as archive:
        for index, song in enumerate(SONGS):
            content = _song_file(song)
            member = tarfile.TarInfo(f"MillionSongSubset/A/{index}/song_{index}.h5")
            member.size = len(content)
            archive.addfile(member, io.BytesIO(content))
    with zipfile.ZipFile(folder / "train_triplets.txt.zip", "w") as archive:
        archive.writestr("train_triplets.txt", "".join(f"{u}\t{s}\t{n}\n" for u, s, n in PLAYS))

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
    for task_id in ("create_buckets", "extract_datasets", "transform_raw_files_to_parquet"):
        run_task(task_id)

    song_keys, user_keys = find_files_in_bucket(client, raw)
    assert sorted(song_keys) == ["song_dataset/song_0.h5", "song_dataset/song_1.h5"]
    assert user_keys == ["user_dataset/train_triplets.txt"]
    assert not (tmp_path / "temp").exists()

    songs = pd.concat(_read_parquet(client, staging, f"song_dataset/song_{i}.parquet") for i in range(len(SONGS)))
    assert songs["song_id"].tolist() == [song["song_id"] for song in SONGS]
    assert songs["name"].tolist() == [song["artist_name"] for song in SONGS]
    assert songs["year"].tolist() == [song["year"] for song in SONGS]
    assert {"location", "latitude", "longitude", "duration", "tempo"} <= set(songs.columns)

    plays = _read_parquet(client, staging, "user_dataset/train_triplets_chunk_0.parquet")
    assert list(plays.itertuples(index=False, name=None)) == PLAYS


def test_second_run_downloads_and_rewrites_nothing(client, buckets, run_task, archive_server):
    """Running the tasks again keeps every object and does not download the archives again."""
    tasks = ("create_buckets", "extract_datasets", "transform_raw_files_to_parquet")
    for task_id in tasks:
        run_task(task_id)
    before = [_object_versions(client, bucket) for bucket in buckets]
    requests_before = len(archive_server[1])

    for task_id in tasks:
        run_task(task_id)

    assert [_object_versions(client, bucket) for bucket in buckets] == before
    assert len(archive_server[1]) == requests_before


def test_transform_completes_a_partial_run(client, buckets, run_task):
    """If an earlier run stopped after the first song, the rerun adds the rest and the user data."""
    raw, staging = buckets
    for task_id in ("create_buckets", "extract_datasets", "transform_raw_files_to_parquet"):
        run_task(task_id)
    complete = set(_object_versions(client, staging))
    for key in complete - {"song_dataset/song_0.parquet"}:
        client.delete_object(Bucket=staging, Key=key)

    run_task("transform_raw_files_to_parquet")

    assert set(_object_versions(client, staging)) == complete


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
