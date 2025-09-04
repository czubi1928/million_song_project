import pytest

from utils import Database
from utils import Logger


@pytest.fixture(scope="session")
def logger():
    """Provides a single logger instance for the entire test session."""
    return Logger()


@pytest.fixture(scope="session")
def db_connection(logger):
    """
    Sets up and tears down a clean, isolated test database for each test function.
    This is the foundation for our end-to-end test.
    """
    """
    # connect to the default 'postgres' db to be able to create our test db
    db_admin = Database(logger, auto_commit=True)
    db_admin.connect()

    # drop the test database if it exists from a previous failed run to ensure a clean slate
    test_db_name = "end_to_end_test_db"  # Use a dedicated name for clarity
    db_admin.execute(f"DROP DATABASE IF EXISTS {test_db_name} WITH (FORCE);")
    db_admin.execute(f"CREATE DATABASE {test_db_name};")

    del db_admin

    # Now, connect to the newly created test database for the actual test
    # NOTE: The main() function will create ITS OWN database connection inside the test DB
    # This fixture's main job is just to create and drop the test database itself

    # YIELD CONTROL TO THE TEST
    yield

    # TEARDOWN
    # reconnect to 'postgres' to drop the test database after the test is done
    db_admin = Database(logger, auto_commit=True)
    db_admin.connect()
    db_admin.execute(f"DROP DATABASE IF EXISTS {test_db_name} WITH (FORCE);")

    del db_admin
    """
    db_name = "data_modeling_with_postgres"
    db = Database(logger, db_name=db_name)

    try:
        db.connect()
        db.execute(f"""SET SEARCH_PATH = warehouse;""")

        yield db  # This 'yield' is only reached if db.connect() succeeds
    except Exception as e:
        logger.critical(f"CRITICAL FIXTURE ERROR: Failed to connect to DB: {e}")

        # Optionally, re-raise the exception to make the test run fail loudly
        # raise
    finally:
        # This part will run, but "db" might not be connected.
        if db and db.conn:
            del db
