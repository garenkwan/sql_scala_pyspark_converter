"""
Tests for configuration manager.

This module tests the TableMappings class including:
- Loading valid YAML files
- Validation of YAML structure
- Table name lookups (forward and reverse)
- Error handling for malformed YAML and missing mappings
"""

import pytest
import tempfile
import os
from pathlib import Path

from sql_scala_pyspark_converter.config import TableMappings
from sql_scala_pyspark_converter.exceptions import ConfigurationError, MappingError


class TestTableMappingsLoading:
    """Test loading valid YAML configuration files."""

    def test_load_valid_yaml_file(self):
        """Test loading a valid YAML configuration file."""
        # Create a temporary YAML file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings:\n')
            f.write('  customers: "customerDF"\n')
            f.write('  orders: "orderDF"\n')
            temp_path = f.name
        
        try:
            config = TableMappings(temp_path)
            assert config.mappings == {'customers': 'customerDF', 'orders': 'orderDF'}
            assert config.reverse_mappings == {'customerDF': 'customers', 'orderDF': 'orders'}
        finally:
            os.unlink(temp_path)

    def test_load_yaml_with_multiple_mappings(self):
        """Test loading YAML with multiple table mappings."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings:\n')
            f.write('  table1: "df1"\n')
            f.write('  table2: "df2"\n')
            f.write('  table3: "df3"\n')
            temp_path = f.name
        
        try:
            config = TableMappings(temp_path)
            assert len(config.mappings) == 3
            assert config.mappings['table1'] == 'df1'
            assert config.mappings['table2'] == 'df2'
            assert config.mappings['table3'] == 'df3'
        finally:
            os.unlink(temp_path)

    def test_load_yaml_with_empty_mappings(self):
        """Test loading YAML with empty mappings dictionary."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings: {}\n')
            temp_path = f.name
        
        try:
            config = TableMappings(temp_path)
            assert config.mappings == {}
            assert config.reverse_mappings == {}
        finally:
            os.unlink(temp_path)


class TestTableMappingsValidation:
    """Test validation of YAML structure."""

    def test_missing_file_raises_configuration_error(self):
        """Test that missing file raises ConfigurationError."""
        with pytest.raises(ConfigurationError) as exc_info:
            TableMappings("nonexistent_file.yaml")
        assert "Configuration file not found" in str(exc_info.value)
        assert "nonexistent_file.yaml" in str(exc_info.value)

    def test_empty_file_raises_configuration_error(self):
        """Test that empty YAML file raises ConfigurationError."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('')
            temp_path = f.name
        
        try:
            with pytest.raises(ConfigurationError) as exc_info:
                TableMappings(temp_path)
            assert "Configuration file is empty" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    def test_missing_version_field_raises_configuration_error(self):
        """Test that missing version field raises ConfigurationError."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('mappings:\n')
            f.write('  customers: "customerDF"\n')
            temp_path = f.name
        
        try:
            with pytest.raises(ConfigurationError) as exc_info:
                TableMappings(temp_path)
            assert "Missing required field 'version'" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    def test_missing_mappings_field_raises_configuration_error(self):
        """Test that missing mappings field raises ConfigurationError."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            temp_path = f.name
        
        try:
            with pytest.raises(ConfigurationError) as exc_info:
                TableMappings(temp_path)
            assert "Missing required field 'mappings'" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    def test_invalid_yaml_syntax_raises_configuration_error(self):
        """Test that invalid YAML syntax raises ConfigurationError."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings:\n')
            f.write('  customers: "customerDF\n')  # Missing closing quote
            temp_path = f.name
        
        try:
            with pytest.raises(ConfigurationError) as exc_info:
                TableMappings(temp_path)
            assert "Failed to parse YAML file" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    def test_non_dict_root_raises_configuration_error(self):
        """Test that non-dictionary root raises ConfigurationError."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('- item1\n')
            f.write('- item2\n')
            temp_path = f.name
        
        try:
            with pytest.raises(ConfigurationError) as exc_info:
                TableMappings(temp_path)
            assert "Configuration file must contain a YAML dictionary" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    def test_non_dict_mappings_raises_configuration_error(self):
        """Test that non-dictionary mappings field raises ConfigurationError."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings: "not a dict"\n')
            temp_path = f.name
        
        try:
            with pytest.raises(ConfigurationError) as exc_info:
                TableMappings(temp_path)
            assert "Field 'mappings' must be a dictionary" in str(exc_info.value)
        finally:
            os.unlink(temp_path)


class TestGetScalaTable:
    """Test get_scala_table() method with valid and missing mappings."""

    def test_get_scala_table_with_valid_mapping(self):
        """Test getting Scala table reference for valid SQL table name."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings:\n')
            f.write('  customers: "customerDF"\n')
            f.write('  orders: "orderDF"\n')
            temp_path = f.name
        
        try:
            config = TableMappings(temp_path)
            assert config.get_scala_table('customers') == 'customerDF'
            assert config.get_scala_table('orders') == 'orderDF'
        finally:
            os.unlink(temp_path)

    def test_get_scala_table_with_missing_mapping_raises_mapping_error(self):
        """Test that missing table mapping raises MappingError."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings:\n')
            f.write('  customers: "customerDF"\n')
            temp_path = f.name
        
        try:
            config = TableMappings(temp_path)
            with pytest.raises(MappingError) as exc_info:
                config.get_scala_table('products')
            assert "Table 'products' not found" in str(exc_info.value)
            assert "does not have a mapping to a DataFrame reference" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    def test_get_scala_table_error_message_includes_resolution(self):
        """Test that MappingError includes resolution suggestion."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings:\n')
            f.write('  customers: "customerDF"\n')
            temp_path = f.name
        
        try:
            config = TableMappings(temp_path)
            with pytest.raises(MappingError) as exc_info:
                config.get_scala_table('orders')
            assert "Resolution:" in str(exc_info.value)
            assert "orders:" in str(exc_info.value)
        finally:
            os.unlink(temp_path)


class TestGetSqlTable:
    """Test get_sql_table() method with reverse lookups."""

    def test_get_sql_table_with_valid_reverse_lookup(self):
        """Test getting SQL table name for valid DataFrame reference."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings:\n')
            f.write('  customers: "customerDF"\n')
            f.write('  orders: "orderDF"\n')
            temp_path = f.name
        
        try:
            config = TableMappings(temp_path)
            assert config.get_sql_table('customerDF') == 'customers'
            assert config.get_sql_table('orderDF') == 'orders'
        finally:
            os.unlink(temp_path)

    def test_get_sql_table_with_missing_mapping_raises_mapping_error(self):
        """Test that missing DataFrame reference raises MappingError."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings:\n')
            f.write('  customers: "customerDF"\n')
            temp_path = f.name
        
        try:
            config = TableMappings(temp_path)
            with pytest.raises(MappingError) as exc_info:
                config.get_sql_table('productDF')
            assert "DataFrame reference 'productDF' not found" in str(exc_info.value)
            assert "does not have a mapping to a SQL table" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    def test_get_sql_table_error_message_includes_resolution(self):
        """Test that MappingError includes resolution suggestion."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings:\n')
            f.write('  customers: "customerDF"\n')
            temp_path = f.name
        
        try:
            config = TableMappings(temp_path)
            with pytest.raises(MappingError) as exc_info:
                config.get_sql_table('orderDF')
            assert "Resolution:" in str(exc_info.value)
            assert "orderDF" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    def test_reverse_mappings_are_bidirectional(self):
        """Test that forward and reverse mappings are consistent."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings:\n')
            f.write('  customers: "customerDF"\n')
            f.write('  orders: "orderDF"\n')
            f.write('  products: "productDF"\n')
            temp_path = f.name
        
        try:
            config = TableMappings(temp_path)
            # Test bidirectional mapping
            for sql_table, df_ref in config.mappings.items():
                assert config.get_scala_table(sql_table) == df_ref
                assert config.get_sql_table(df_ref) == sql_table
        finally:
            os.unlink(temp_path)


class TestConfigurationErrorMessages:
    """Test that ConfigurationError messages are descriptive."""

    def test_malformed_yaml_error_includes_suggestions(self):
        """Test that malformed YAML error includes helpful suggestions."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings:\n')
            f.write('\tcustomers: "customerDF"\n')  # Tab instead of spaces
            temp_path = f.name
        
        try:
            with pytest.raises(ConfigurationError) as exc_info:
                TableMappings(temp_path)
            error_message = str(exc_info.value)
            assert "Failed to parse YAML file" in error_message or "Resolution:" in error_message
        finally:
            os.unlink(temp_path)

    def test_missing_file_error_includes_example_structure(self):
        """Test that missing file error includes example YAML structure."""
        with pytest.raises(ConfigurationError) as exc_info:
            TableMappings("missing.yaml")
        assert "Resolution:" in str(exc_info.value)
        assert "version:" in str(exc_info.value)
        assert "mappings:" in str(exc_info.value)

    def test_unreadable_file_raises_configuration_error(self):
        """Test that unreadable file raises ConfigurationError."""
        # Create a file with no read permissions
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings:\n')
            f.write('  customers: "customerDF"\n')
            temp_path = f.name
        
        try:
            # Remove read permissions
            os.chmod(temp_path, 0o000)
            with pytest.raises(ConfigurationError) as exc_info:
                TableMappings(temp_path)
            assert "Failed to read configuration file" in str(exc_info.value) or "Configuration file not found" in str(exc_info.value)
        finally:
            # Restore permissions and delete
            os.chmod(temp_path, 0o644)
            os.unlink(temp_path)
