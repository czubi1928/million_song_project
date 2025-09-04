import pytest


@pytest.mark.schema_check
def test_schema_and_tables_exist(db_connection):
    """Checks if the 'warehouse' schema and all expected tables exist."""
    # check for schema
    schema_query = """SELECT 1 FROM pg_namespace WHERE nspname = 'warehouse';"""
    schema_result = db_connection.execute(schema_query)

    assert len(schema_result) == 1, 'Schema "warehouse" does not exist.'

    # check for tables
    tables = ["one_big_table", "dim_artists", "dim_songs", "dim_users", "fact_plays"]

    for table in tables:
        table_query = f"SELECT 1 FROM pg_tables WHERE schemaname = 'warehouse' AND tablename = '{table}';"
        table_result = db_connection.execute(table_query)

        assert (
            len(table_result) == 1
        ), f"Table '{table}' does not exist in 'warehouse' schema."


class TestDimensionTables:
    """Tests for the dimension tables (artists, songs, users)."""

    @pytest.mark.row_count
    def test_dim_artists_row_count(self, db_connection):
        """dim_artists should have one row for each unique artist_id in staging."""
        query = """
        SELECT
            (SELECT COUNT(*) FROM dim_artists) as dim_count,
            (SELECT COUNT(DISTINCT artist_id) FROM staging.metadata_songs) as staging_count;
        """
        counts = db_connection.execute(query)[0]
        assert (
            counts["dim_count"] == counts["staging_count"]
        ), "Row count mismatch in dim_artists."
        assert counts["dim_count"] > 0, "dim_artists should not be empty."

    @pytest.mark.uniqueness
    def test_dim_artists_uniqueness(self, db_connection):
        """The artist_id in dim_artists must be unique."""
        query = "SELECT artist_id, COUNT(*) FROM dim_artists GROUP BY artist_id HAVING COUNT(*) > 1;"
        duplicates = db_connection.execute(query)
        assert (
            len(duplicates) == 0
        ), f"Found duplicate artist_ids in dim_artists: {duplicates}"

    @pytest.mark.null_check
    def test_dim_songs_not_null_keys(self, db_connection):
        """Check that primary business keys in dim_songs are not null."""
        query = "SELECT COUNT(*) as null_count FROM dim_songs WHERE song_id IS NULL OR song_title IS NULL;"
        result = db_connection.execute(query)[0]
        assert result["null_count"] == 0, "Found NULL values in song_id or song_title."

    @pytest.mark.transformation
    def test_dim_songs_year_transformation(self, db_connection):
        """Years <= 0 in staging should be NULL in dim_songs."""
        query = "SELECT COUNT(*) as bad_years FROM dim_songs WHERE song_year <= 0;"
        result = db_connection.execute(query)[0]
        assert result["bad_years"] == 0, "Found non-positive years in dim_songs."

    @pytest.mark.transformation
    def test_dim_songs_mode_transformation(self, db_connection):
        """Mode should be 'Major', 'Minor', or NULL."""
        query = "SELECT COUNT(*) as invalid_modes FROM dim_songs WHERE song_mode NOT IN ('Major', 'Minor') AND song_mode IS NOT NULL;"
        result = db_connection.execute(query)[0]
        assert result["invalid_modes"] == 0, "Found invalid values in song_mode."

    @pytest.mark.uniqueness
    def test_dim_users_uniqueness(self, db_connection):
        """The user_id in dim_users must be unique."""
        query = "SELECT user_id, COUNT(*) FROM dim_users GROUP BY user_id HAVING COUNT(*) > 1;"
        duplicates = db_connection.execute(query)
        assert len(duplicates) == 0, "Found duplicate user_ids in dim_users."


class TestFactTable:
    """Tests for the fact_plays table."""

    @pytest.mark.row_count
    def test_fact_plays_row_count(self, db_connection):
        """The number of rows in fact_plays should match the source data."""
        # Assuming one row per entry in staging.metadata_users
        query = """
            SELECT COUNT(*) AS fact_count FROM fact_plays;
        """
        counts = db_connection.execute(query)[0]
        assert counts["fact_count"] == 772661, "Row count mismatch in fact_plays."

    @pytest.mark.referential_integrity
    def test_fact_plays_no_orphan_artists(self, db_connection):
        """Every artist_sk in fact_plays must exist in dim_artists."""
        query = """
        SELECT COUNT(fp.play_pk) as orphan_count
        FROM fact_plays fp
        LEFT JOIN dim_artists da ON fp.artist_sk = da.artist_sk
        WHERE da.artist_sk IS NULL;
        """
        result = db_connection.execute(query)[0]
        assert (
            result["orphan_count"] == 0
        ), "Found orphan artist foreign keys in fact_plays."

    @pytest.mark.referential_integrity
    def test_fact_plays_no_orphan_songs(self, db_connection):
        """Every song_sk in fact_plays must exist in dim_songs."""
        query = """
        SELECT COUNT(fp.play_pk) as orphan_count
        FROM fact_plays fp
        LEFT JOIN dim_songs ds ON fp.song_sk = ds.song_sk
        WHERE ds.song_sk IS NULL;
        """
        result = db_connection.execute(query)[0]
        assert (
            result["orphan_count"] == 0
        ), "Found orphan song foreign keys in fact_plays."

    @pytest.mark.null_check
    def test_fact_plays_no_null_fks(self, db_connection):
        """Foreign keys in fact_plays should not be NULL."""
        query = "SELECT COUNT(*) as null_fks FROM fact_plays WHERE artist_sk IS NULL OR song_sk IS NULL OR user_sk IS NULL;"
        result = db_connection.execute(query)[0]
        assert result["null_fks"] == 0, "Found NULL foreign keys in fact_plays."

    @pytest.mark.transformation
    def test_fact_plays_play_count_positive(self, db_connection):
        """Check if all play_count values are positive."""
        query = "SELECT COUNT(*) as non_positive_count FROM fact_plays WHERE play_count <= 0;"
        result = db_connection.execute(query)[0]
        assert result["non_positive_count"] == 0, "Found non-positive play counts."
