"""Tests for structured logging utilities."""
import pytest
import logging

from logging_utils import StructuredLogger, get_logger, log_performance


class TestStructuredLogger:
    """Test StructuredLogger class."""
    
    def test_create_logger(self):
        """Test creating a structured logger."""
        logger = StructuredLogger("test_logger")
        assert logger.logger.name == "test_logger"
        assert logger.context == {}
        assert logger.correlation_id is None
    
    def test_set_correlation_id(self):
        """Test setting correlation ID."""
        logger = StructuredLogger("test_logger")
        corr_id = logger.set_correlation_id("test-123")
        assert logger.correlation_id == "test-123"
        assert corr_id == "test-123"
    
    def test_set_correlation_id_auto_generate(self):
        """Test auto-generating correlation ID."""
        logger = StructuredLogger("test_logger")
        corr_id = logger.set_correlation_id()
        assert logger.correlation_id is not None
        assert len(logger.correlation_id) > 0
    
    def test_add_context(self):
        """Test adding context."""
        logger = StructuredLogger("test_logger")
        logger.add_context(user_id=123, request_id="abc")
        assert logger.context == {"user_id": 123, "request_id": "abc"}
    
    def test_clear_context(self):
        """Test clearing context."""
        logger = StructuredLogger("test_logger")
        logger.add_context(user_id=123)
        logger.set_correlation_id("test-123")
        logger.clear_context()
        assert logger.context == {}
        assert logger.correlation_id is None
    
    def test_context_manager(self):
        """Test context manager for temporary context."""
        logger = StructuredLogger("test_logger")
        logger.add_context(global_key="global_value")
        
        with logger.context_manager(temp_key="temp_value"):
            assert logger.context == {
                "global_key": "global_value",
                "temp_key": "temp_value"
            }
        
        # After context manager, temp_key should be gone
        assert logger.context == {"global_key": "global_value"}


class TestGetLogger:
    """Test get_logger function."""
    
    def test_get_logger(self):
        """Test getting a logger."""
        logger = get_logger("test_module")
        assert isinstance(logger, StructuredLogger)
        assert logger.logger.name == "test_module"


class TestLogPerformance:
    """Test log_performance decorator."""
    
    def test_log_performance_success(self, caplog):
        """Test performance logging for successful function."""
        logger = get_logger("test")
        
        @log_performance(logger=logger)
        def test_function():
            return "success"
        
        with caplog.at_level(logging.INFO):
            result = test_function()
        
        assert result == "success"
        # Check that logging occurred (at least Starting and Completed messages)
        assert len(caplog.records) >= 2
    
    def test_log_performance_failure(self, caplog):
        """Test performance logging for failed function."""
        logger = get_logger("test")
        
        @log_performance(logger=logger)
        def failing_function():
            raise ValueError("Test error")
        
        with caplog.at_level(logging.INFO):
            with pytest.raises(ValueError):
                failing_function()
        
        # Should log Starting and Failed messages
        assert len(caplog.records) >= 2
        assert any("Failed" in record.message for record in caplog.records)
