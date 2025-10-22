"""Tests for custom exceptions."""
import pytest

from exceptions import (
    MillionSongException,
    ConfigurationError,
    S3OperationError,
    DataExtractionError,
    DataTransformationError,
    ArchiveExtractionError,
    DownloadError,
    ValidationError
)


class TestMillionSongException:
    """Test base exception."""
    
    def test_base_exception_message(self):
        """Test base exception message."""
        exc = MillionSongException("Test error")
        assert exc.message == "Test error"
        assert str(exc) == "Test error"


class TestS3OperationError:
    """Test S3OperationError."""
    
    def test_s3_error_with_bucket(self):
        """Test S3 error with bucket info."""
        exc = S3OperationError("Upload failed", bucket="test-bucket")
        assert exc.bucket == "test-bucket"
        assert "test-bucket" in str(exc)
    
    def test_s3_error_with_bucket_and_key(self):
        """Test S3 error with bucket and key."""
        exc = S3OperationError("Upload failed", bucket="test-bucket", key="file.txt")
        assert exc.bucket == "test-bucket"
        assert exc.key == "file.txt"
        assert "test-bucket" in str(exc)
        assert "file.txt" in str(exc)


class TestDataExtractionError:
    """Test DataExtractionError."""
    
    def test_extraction_error_with_file_path(self):
        """Test extraction error with file path."""
        exc = DataExtractionError("Failed to extract", file_path="/tmp/data.h5")
        assert exc.file_path == "/tmp/data.h5"
        assert "/tmp/data.h5" in str(exc)


class TestDownloadError:
    """Test DownloadError."""
    
    def test_download_error_with_url(self):
        """Test download error with URL."""
        exc = DownloadError("Download failed", url="http://example.com")
        assert exc.url == "http://example.com"
        assert "http://example.com" in str(exc)
    
    def test_download_error_with_status_code(self):
        """Test download error with status code."""
        exc = DownloadError("Download failed", url="http://example.com", status_code=404)
        assert exc.status_code == 404
        assert "404" in str(exc)


class TestValidationError:
    """Test ValidationError."""
    
    def test_validation_error_with_field(self):
        """Test validation error with field."""
        exc = ValidationError("Invalid value", field="user_id", value="123")
        assert exc.field == "user_id"
        assert exc.value == "123"
        assert "user_id" in str(exc)
        assert "123" in str(exc)
