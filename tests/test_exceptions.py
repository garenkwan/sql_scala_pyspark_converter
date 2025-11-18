"""
Tests for custom exception classes.

This module tests that all exception classes can be instantiated
and that the inheritance hierarchy is correct.
"""

import pytest
from sql_scala_pyspark_converter.exceptions import (
    ConverterError,
    DetectionError,
    ParseError,
    MappingError,
    UnsupportedOperationError,
    ConfigurationError,
)


class TestExceptionInstantiation:
    """Test that all exception classes can be instantiated."""

    def test_converter_error_instantiation(self):
        """Test ConverterError can be instantiated with a message."""
        error = ConverterError("Test error message")
        assert str(error) == "Test error message"
        assert isinstance(error, Exception)

    def test_detection_error_instantiation(self):
        """Test DetectionError can be instantiated with a message."""
        error = DetectionError("Could not detect language")
        assert str(error) == "Could not detect language"
        assert isinstance(error, Exception)

    def test_parse_error_instantiation(self):
        """Test ParseError can be instantiated with a message."""
        error = ParseError("Invalid syntax at line 5")
        assert str(error) == "Invalid syntax at line 5"
        assert isinstance(error, Exception)

    def test_mapping_error_instantiation(self):
        """Test MappingError can be instantiated with a message."""
        error = MappingError("Table 'customers' not found in mappings")
        assert str(error) == "Table 'customers' not found in mappings"
        assert isinstance(error, Exception)

    def test_unsupported_operation_error_instantiation(self):
        """Test UnsupportedOperationError can be instantiated with a message."""
        error = UnsupportedOperationError("Window functions not supported")
        assert str(error) == "Window functions not supported"
        assert isinstance(error, Exception)

    def test_configuration_error_instantiation(self):
        """Test ConfigurationError can be instantiated with a message."""
        error = ConfigurationError("Invalid YAML structure")
        assert str(error) == "Invalid YAML structure"
        assert isinstance(error, Exception)


class TestExceptionInheritance:
    """Test the exception inheritance hierarchy."""

    def test_converter_error_inherits_from_exception(self):
        """Test ConverterError inherits from Exception."""
        assert issubclass(ConverterError, Exception)

    def test_detection_error_inherits_from_converter_error(self):
        """Test DetectionError inherits from ConverterError."""
        assert issubclass(DetectionError, ConverterError)
        assert issubclass(DetectionError, Exception)

    def test_parse_error_inherits_from_converter_error(self):
        """Test ParseError inherits from ConverterError."""
        assert issubclass(ParseError, ConverterError)
        assert issubclass(ParseError, Exception)

    def test_mapping_error_inherits_from_converter_error(self):
        """Test MappingError inherits from ConverterError."""
        assert issubclass(MappingError, ConverterError)
        assert issubclass(MappingError, Exception)

    def test_unsupported_operation_error_inherits_from_converter_error(self):
        """Test UnsupportedOperationError inherits from ConverterError."""
        assert issubclass(UnsupportedOperationError, ConverterError)
        assert issubclass(UnsupportedOperationError, Exception)

    def test_configuration_error_inherits_from_converter_error(self):
        """Test ConfigurationError inherits from ConverterError."""
        assert issubclass(ConfigurationError, ConverterError)
        assert issubclass(ConfigurationError, Exception)


class TestExceptionCatching:
    """Test that exceptions can be caught properly."""

    def test_catch_specific_exception(self):
        """Test catching a specific exception type."""
        with pytest.raises(DetectionError) as exc_info:
            raise DetectionError("Test detection error")
        assert "Test detection error" in str(exc_info.value)

    def test_catch_with_base_converter_error(self):
        """Test that specific exceptions can be caught as ConverterError."""
        with pytest.raises(ConverterError):
            raise ParseError("Test parse error")

    def test_catch_all_derived_exceptions_as_converter_error(self):
        """Test that all derived exceptions can be caught as ConverterError."""
        exceptions_to_test = [
            DetectionError("test"),
            ParseError("test"),
            MappingError("test"),
            UnsupportedOperationError("test"),
            ConfigurationError("test"),
        ]

        for exception in exceptions_to_test:
            with pytest.raises(ConverterError):
                raise exception
