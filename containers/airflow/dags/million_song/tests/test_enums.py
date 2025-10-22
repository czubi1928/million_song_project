"""Tests for enumerations."""
import pytest

from enums import DatasetType, ArchiveType, S3BucketType, FileExtension


class TestDatasetType:
    """Test DatasetType enum."""
    
    def test_dataset_types_exist(self):
        """Test that all dataset types are defined."""
        assert DatasetType.SONG.value == "song_dataset"
        assert DatasetType.USER.value == "user_dataset"
    
    def test_string_conversion(self):
        """Test string conversion."""
        assert str(DatasetType.SONG) == "song_dataset"
        assert str(DatasetType.USER) == "user_dataset"


class TestArchiveType:
    """Test ArchiveType enum."""
    
    def test_archive_types_exist(self):
        """Test that all archive types are defined."""
        assert ArchiveType.TAR_GZ.value == "tar.gz"
        assert ArchiveType.ZIP.value == "zip"
    
    def test_extension_property(self):
        """Test extension property."""
        assert ArchiveType.TAR_GZ.extension == ".tar.gz"
        assert ArchiveType.ZIP.extension == ".zip"
    
    def test_from_filename_tar_gz(self):
        """Test from_filename with tar.gz file."""
        result = ArchiveType.from_filename('data.tar.gz')
        assert result == ArchiveType.TAR_GZ
    
    def test_from_filename_zip(self):
        """Test from_filename with zip file."""
        result = ArchiveType.from_filename('data.zip')
        assert result == ArchiveType.ZIP
    
    def test_from_filename_unknown(self):
        """Test from_filename with unknown extension."""
        result = ArchiveType.from_filename('data.txt')
        assert result is None


class TestS3BucketType:
    """Test S3BucketType enum."""
    
    def test_bucket_types_exist(self):
        """Test that all bucket types are defined."""
        assert S3BucketType.RAW.value == "raw"
        assert S3BucketType.STAGING.value == "staging"


class TestFileExtension:
    """Test FileExtension enum."""
    
    def test_file_extensions_exist(self):
        """Test that all file extensions are defined."""
        assert FileExtension.H5.value == ".h5"
        assert FileExtension.HDF5.value == ".hdf5"
        assert FileExtension.TXT.value == ".txt"
        assert FileExtension.PARQUET.value == ".parquet"
        assert FileExtension.CSV.value == ".csv"
