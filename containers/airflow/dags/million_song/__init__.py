"""
Million Song Dataset - Lakehouse ELT Pipeline

A modern data engineering project for processing the Million Song Dataset
using Airflow, MinIO (S3), DuckDB, and dbt.

Version: 1.0.0
"""

__version__ = "1.0.0"
__author__ = "Data Engineering Team"
__all__ = [
    # Core modules
    "config",
    "extract",
    "transform",
    
    # Enumerations
    "enums",
    
    # Type hints
    "type_hints",
    
    # Utilities
    "utils",
]

# Package metadata
PACKAGE_NAME = "million_song"
DESCRIPTION = "Million Song Dataset ELT Pipeline with Lakehouse Architecture"
