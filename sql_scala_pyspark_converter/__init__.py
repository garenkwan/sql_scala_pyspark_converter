"""
SQL/Scala/PySpark Query Converter

A Python module for converting queries between SQL, Scala Spark, and PySpark formats.
"""

__version__ = "0.1.0"
__author__ = "Data Analytics Team"

from .api import to_sql, to_scala, to_pyspark, detect_language
from .exceptions import (
    ConverterError,
    DetectionError,
    ParseError,
    MappingError,
    UnsupportedOperationError,
    ConfigurationError,
)

__all__ = [
    "to_sql",
    "to_scala",
    "to_pyspark",
    "detect_language",
    "ConverterError",
    "DetectionError",
    "ParseError",
    "MappingError",
    "UnsupportedOperationError",
    "ConfigurationError",
]
