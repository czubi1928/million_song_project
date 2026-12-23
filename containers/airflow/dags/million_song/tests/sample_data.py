"""Small archives with the same layout as the Million Song and Taste Profile downloads.

The integration tests use them, and the CI runs the whole DAG on them. To create the files:

    python tests/sample_data.py <folder>
"""

import io
import sys
import tarfile
import zipfile
from pathlib import Path

import h5py
import numpy as np

SONG_ARCHIVE = "millionsongsubset.tar.gz"
USER_ARCHIVE = "train_triplets.txt.zip"

ANALYSIS_TYPE = [("duration", "f8"), ("tempo", "f8"), ("key", "i4"), ("mode", "i4"), ("loudness", "f8")]
METADATA_TYPE = [
    ("song_id", "S32"),
    ("title", "S64"),
    ("release", "S64"),
    ("artist_id", "S32"),
    ("artist_name", "S64"),
    ("artist_location", "S64"),
    ("artist_latitude", "f8"),
    ("artist_longitude", "f8"),
]

# Contains the special cases the dbt models handle: an artist with two names, a missing location,
# an unknown year, and a song nobody played
SONGS = [
    {
        "analysis": (210.5, 120.0, 5, 1, -7.5),
        "metadata": (b"SOAAA", b"First", b"Album One", b"AR1", b"Artist One", b"Warsaw", 52.2, 21.0),
        "year": 1999,
    },
    {
        "analysis": (185.25, 98.4, 0, 0, -11.2),
        "metadata": (b"SOBBB", b"Second", b"Album One", b"AR1", b"Artist One / Guest", b"Warsaw", np.nan, np.nan),
        "year": 2005,
    },
    {
        "analysis": (301.0, 0.0, 11, 1, -5.1),
        "metadata": (b"SOCCC", b"Third", b"Album Two", b"AR2", b"Artist Two", b"", np.nan, np.nan),
        "year": 0,
    },
    {
        "analysis": (99.9, 140.2, 7, 0, -9.0),
        "metadata": (b"SODDD", b"Fourth", b"Album Three", b"AR3", b"Artist Three", b"Oslo", 59.9, 10.7),
        "year": 2010,
    },
]

# The last row refers to a song that is not in the song archive, as in the real data
PLAYS = [
    ("user1", "SOAAA", 3),
    ("user1", "SOBBB", 1),
    ("user2", "SOAAA", 7),
    ("user3", "SOCCC", 2),
    ("user3", "SOZZZ", 9),
]


def song_file(song: dict) -> bytes:
    """Build an HDF5 file with the three compound datasets the pipeline reads."""
    buffer = io.BytesIO()
    with h5py.File(buffer, "w") as h5_file:
        h5_file["/analysis/songs"] = np.array([song["analysis"]], dtype=ANALYSIS_TYPE)
        h5_file["/metadata/songs"] = np.array([song["metadata"]], dtype=METADATA_TYPE)
        h5_file["/musicbrainz/songs"] = np.array([(song["year"],)], dtype=[("year", "i4")])
    return buffer.getvalue()


def write_archives(folder: Path) -> None:
    """Write the song archive and the user archive to a folder."""
    folder.mkdir(parents=True, exist_ok=True)
    with tarfile.open(folder / SONG_ARCHIVE, "w:gz") as archive:
        for index, song in enumerate(SONGS):
            content = song_file(song)
            member = tarfile.TarInfo(f"MillionSongSubset/A/{index}/song_{index}.h5")
            member.size = len(content)
            archive.addfile(member, io.BytesIO(content))
    with zipfile.ZipFile(folder / USER_ARCHIVE, "w") as archive:
        archive.writestr("train_triplets.txt", "".join(f"{user}\t{song}\t{count}\n" for user, song, count in PLAYS))


if __name__ == "__main__":
    write_archives(Path(sys.argv[1]))
