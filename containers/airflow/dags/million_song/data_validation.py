"""Data validation using Great Expectations."""
import logging
from pathlib import Path
from typing import Any

try:
    from great_expectations.checkpoint import SimpleCheckpoint
    from great_expectations.core.batch import RuntimeBatchRequest

    import great_expectations as gx
    GX_AVAILABLE = True
except ImportError:
    GX_AVAILABLE = False
    gx = None

from exceptions import ValidationError

logger = logging.getLogger(__name__)


class DataValidator:
    """
    Data validation using Great Expectations.
    
    Validates data quality and schema compliance for Million Song datasets.
    """
    
    def __init__(self, context_root_dir: str | Path):
        """
        Initialize data validator.
        
        Args:
            context_root_dir: Root directory for Great Expectations context.
            
        Raises:
            ValidationError: If Great Expectations is not installed.
        """
        if not GX_AVAILABLE:
            raise ValidationError(
                "Great Expectations is not installed. "
                "Install with: pip install great-expectations"
            )
        
        self.context_root_dir = Path(context_root_dir)
        self.context = self._get_or_create_context()
    
    def _get_or_create_context(self):
        """Get or create Great Expectations context."""
        try:
            context = gx.get_context(context_root_dir=str(self.context_root_dir))
            logger.info("Loaded existing Great Expectations context")
            return context
        except Exception:
            logger.info("Creating new Great Expectations context")
            context = gx.get_context(
                context_root_dir=str(self.context_root_dir),
                mode="file"
            )
            return context
    
    def create_expectation_suite_songs(self, suite_name: str = "songs_suite") -> None:
        """
        Create expectation suite for song data.
        
        Args:
            suite_name: Name of the expectation suite.
        """
        try:
            suite = self.context.get_expectation_suite(suite_name)
            logger.info(f"Expectation suite '{suite_name}' already exists")
        except Exception:
            suite = self.context.create_expectation_suite(
                expectation_suite_name=suite_name,
                overwrite_existing=True
            )
            
            # Define expectations for song data
            expectations = [
                # Column existence
                {
                    "expectation_type": "expect_column_to_exist",
                    "kwargs": {"column": "track_id"}
                },
                {
                    "expectation_type": "expect_column_to_exist",
                    "kwargs": {"column": "song_id"}
                },
                {
                    "expectation_type": "expect_column_to_exist",
                    "kwargs": {"column": "title"}
                },
                {
                    "expectation_type": "expect_column_to_exist",
                    "kwargs": {"column": "artist_id"}
                },
                {
                    "expectation_type": "expect_column_to_exist",
                    "kwargs": {"column": "name"}
                },
                # Value constraints
                {
                    "expectation_type": "expect_column_values_to_not_be_null",
                    "kwargs": {"column": "track_id"}
                },
                {
                    "expectation_type": "expect_column_values_to_not_be_null",
                    "kwargs": {"column": "song_id"}
                },
                {
                    "expectation_type": "expect_column_values_to_be_unique",
                    "kwargs": {"column": "track_id"}
                },
                # Numeric ranges
                {
                    "expectation_type": "expect_column_values_to_be_between",
                    "kwargs": {
                        "column": "duration",
                        "min_value": 0,
                        "max_value": 3600  # 1 hour max
                    }
                },
                {
                    "expectation_type": "expect_column_values_to_be_between",
                    "kwargs": {
                        "column": "tempo",
                        "min_value": 0,
                        "max_value": 300
                    }
                },
                {
                    "expectation_type": "expect_column_values_to_be_between",
                    "kwargs": {
                        "column": "loudness",
                        "min_value": -60,
                        "max_value": 10
                    }
                },
            ]
            
            for expectation in expectations:
                suite.add_expectation(**expectation)
            
            self.context.save_expectation_suite(suite)
            logger.info(f"Created expectation suite: {suite_name}")
    
    def create_expectation_suite_users(self, suite_name: str = "users_suite") -> None:
        """
        Create expectation suite for user data.
        
        Args:
            suite_name: Name of the expectation suite.
        """
        try:
            suite = self.context.get_expectation_suite(suite_name)
            logger.info(f"Expectation suite '{suite_name}' already exists")
        except Exception:
            suite = self.context.create_expectation_suite(
                expectation_suite_name=suite_name,
                overwrite_existing=True
            )
            
            # Define expectations for user data
            expectations = [
                # Column existence
                {
                    "expectation_type": "expect_column_to_exist",
                    "kwargs": {"column": "user_id"}
                },
                {
                    "expectation_type": "expect_column_to_exist",
                    "kwargs": {"column": "song_id"}
                },
                {
                    "expectation_type": "expect_column_to_exist",
                    "kwargs": {"column": "play_count"}
                },
                # Value constraints
                {
                    "expectation_type": "expect_column_values_to_not_be_null",
                    "kwargs": {"column": "user_id"}
                },
                {
                    "expectation_type": "expect_column_values_to_not_be_null",
                    "kwargs": {"column": "song_id"}
                },
                {
                    "expectation_type": "expect_column_values_to_be_between",
                    "kwargs": {
                        "column": "play_count",
                        "min_value": 1,
                        "max_value": 10000
                    }
                },
            ]
            
            for expectation in expectations:
                suite.add_expectation(**expectation)
            
            self.context.save_expectation_suite(suite)
            logger.info(f"Created expectation suite: {suite_name}")
    
    def validate_dataframe(
        self,
        df: Any,  # pandas.DataFrame
        suite_name: str,
        batch_name: str = "batch"
    ) -> dict[str, Any]:
        """
        Validate a pandas DataFrame.
        
        Args:
            df: Pandas DataFrame to validate.
            suite_name: Name of expectation suite to use.
            batch_name: Name for this batch.
            
        Returns:
            Validation results dictionary.
            
        Raises:
            ValidationError: If validation fails critically.
        """
        try:
            # Create batch request
            batch_request = RuntimeBatchRequest(
                datasource_name="runtime_datasource",
                data_connector_name="runtime_data_connector",
                data_asset_name=batch_name,
                runtime_parameters={"batch_data": df},
                batch_identifiers={"batch_id": batch_name}
            )
            
            # Create checkpoint
            checkpoint_config = {
                "name": f"{suite_name}_checkpoint",
                "config_version": 1,
                "class_name": "SimpleCheckpoint",
                "validations": [
                    {
                        "batch_request": batch_request,
                        "expectation_suite_name": suite_name
                    }
                ]
            }
            
            checkpoint = SimpleCheckpoint(
                f"{suite_name}_checkpoint",
                self.context,
                **checkpoint_config
            )
            
            # Run validation
            results = checkpoint.run()
            
            # Check if validation passed
            if not results.success:
                logger.warning(f"Validation failed for {batch_name}")
                failures = []
                for validation_result in results.run_results.values():
                    for result in validation_result['validation_result']['results']:
                        if not result['success']:
                            failures.append({
                                'expectation_type': result['expectation_config']['expectation_type'],
                                'column': result['expectation_config']['kwargs'].get('column'),
                                'details': result.get('result', {})
                            })
                
                return {
                    'success': False,
                    'batch_name': batch_name,
                    'suite_name': suite_name,
                    'failures': failures
                }
            
            logger.info(f"Validation passed for {batch_name}")
            return {
                'success': True,
                'batch_name': batch_name,
                'suite_name': suite_name
            }
            
        except Exception as e:
            raise ValidationError(f"Validation failed: {e}") from e


def setup_great_expectations(context_dir: str | Path) -> DataValidator:
    """
    Setup Great Expectations for the project.
    
    Args:
        context_dir: Directory for GX context.
        
    Returns:
        DataValidator instance.
    """
    validator = DataValidator(context_dir)
    
    # Create expectation suites
    validator.create_expectation_suite_songs()
    validator.create_expectation_suite_users()
    
    logger.info("Great Expectations setup complete")
    return validator
