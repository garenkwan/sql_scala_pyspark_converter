"""
Integration tests for the public API functions.

This module tests the three main API functions (to_sql, to_scala, to_pyspark)
with various input types including passthrough scenarios and conversions.
Tests cover all conversion paths and error handling.
"""

import pytest
from sql_scala_pyspark_converter.api import to_sql, to_scala, to_pyspark
from sql_scala_pyspark_converter.exceptions import (
    DetectionError,
    ParseError,
    MappingError,
    ConfigurationError,
    ConverterError
)


class TestToSQLFunction:
    """Test to_sql() function with various input types."""
    
    def test_to_sql_with_sql_input_passthrough(self):
        """Test to_sql() with SQL input returns unchanged (passthrough)."""
        sql_query = "SELECT id, name FROM customers WHERE status = 'active'"
        result = to_sql(sql_query)
        assert result == sql_query
    
    def test_to_sql_with_scala_input_conversion(self):
        """Test to_sql() with Scala input performs conversion."""
        scala_query = 'customerDF.select($"id", $"name")'
        result = to_sql(scala_query)
        
        # Verify SQL output
        assert "SELECT" in result.upper()
        assert "FROM" in result.upper()
        assert "id" in result
        assert "name" in result
        assert "customers" in result.lower()
    
    def test_to_sql_with_pyspark_input_conversion(self):
        """Test to_sql() with PySpark input performs conversion."""
        pyspark_query = 'customerDF.select(col("id"), col("name"))'
        result = to_sql(pyspark_query)
        
        # Verify SQL output
        assert "SELECT" in result.upper()
        assert "FROM" in result.upper()
        assert "id" in result
        assert "name" in result
        assert "customers" in result.lower()
    
    def test_to_sql_with_scala_filter(self):
        """Test to_sql() converts Scala filter to WHERE clause."""
        scala_query = 'customerDF.select($"id", $"name").filter($"status" === "active")'
        result = to_sql(scala_query)
        
        assert "SELECT" in result.upper()
        assert "WHERE" in result.upper()
        assert "status" in result
        assert "active" in result
    
    def test_to_sql_with_pyspark_filter(self):
        """Test to_sql() converts PySpark filter to WHERE clause."""
        pyspark_query = 'customerDF.select(col("id"), col("name")).filter(col("status") == "active")'
        result = to_sql(pyspark_query)
        
        assert "SELECT" in result.upper()
        assert "WHERE" in result.upper()
        assert "status" in result
        assert "active" in result
    
    def test_to_sql_with_scala_join(self):
        """Test to_sql() converts Scala join to SQL JOIN."""
        scala_query = 'customerDF.join(orderDF, $"id" === $"customer_id")'
        result = to_sql(scala_query)
        
        assert "JOIN" in result.upper()
        assert "customers" in result.lower()
        assert "orders" in result.lower()
    
    def test_to_sql_with_pyspark_join(self):
        """Test to_sql() converts PySpark join to SQL JOIN."""
        pyspark_query = 'customerDF.join(orderDF, col("id") == col("customer_id"))'
        result = to_sql(pyspark_query)
        
        assert "JOIN" in result.upper()
        assert "customers" in result.lower()
        assert "orders" in result.lower()


class TestToScalaFunction:
    """Test to_scala() function with various input types."""
    
    def test_to_scala_with_sql_input_conversion(self):
        """Test to_scala() with SQL input performs conversion."""
        sql_query = "SELECT id, name FROM customers"
        result = to_scala(sql_query)
        
        # Verify Scala output
        assert "customerDF" in result
        assert "select" in result
        assert "$" in result  # Scala column syntax
        assert "id" in result
        assert "name" in result
    
    def test_to_scala_with_scala_input_passthrough(self):
        """Test to_scala() with Scala input returns unchanged (passthrough)."""
        scala_query = 'customerDF.select($"id", $"name").filter($"status" === "active")'
        result = to_scala(scala_query)
        assert result == scala_query
    
    def test_to_scala_with_pyspark_input_conversion(self):
        """Test to_scala() with PySpark input performs conversion."""
        pyspark_query = 'customerDF.select(col("id"), col("name"))'
        result = to_scala(pyspark_query)
        
        # Verify Scala output
        assert "select" in result
        assert "$" in result  # Scala column syntax
        assert "id" in result
        assert "name" in result
    
    def test_to_scala_with_sql_where(self):
        """Test to_scala() converts SQL WHERE to Scala filter."""
        sql_query = "SELECT id, name FROM customers WHERE status = 'active'"
        result = to_scala(sql_query)
        
        assert "customerDF" in result
        assert "filter" in result
        assert "status" in result
        assert "active" in result
        assert "===" in result  # Scala equality operator
    
    def test_to_scala_with_pyspark_filter(self):
        """Test to_scala() converts PySpark filter to Scala filter."""
        pyspark_query = 'customerDF.select(col("id")).filter(col("status") == "active")'
        result = to_scala(pyspark_query)
        
        assert "filter" in result
        assert "status" in result
        assert "active" in result
        assert "===" in result  # Scala equality operator
    
    def test_to_scala_with_sql_join(self):
        """Test to_scala() converts SQL JOIN to Scala join."""
        sql_query = """
        SELECT c.id, o.order_id
        FROM customers c
        JOIN orders o ON c.id = o.customer_id
        """
        result = to_scala(sql_query)
        
        assert "customerDF" in result
        assert "orderDF" in result
        assert "join" in result
    
    def test_to_scala_with_pyspark_join(self):
        """Test to_scala() converts PySpark join to Scala join."""
        pyspark_query = 'customerDF.join(orderDF, col("id") == col("customer_id"))'
        result = to_scala(pyspark_query)
        
        assert "join" in result
        assert "customerDF" in result
        assert "orderDF" in result


class TestToPySparkFunction:
    """Test to_pyspark() function with various input types."""
    
    def test_to_pyspark_with_sql_input_conversion(self):
        """Test to_pyspark() with SQL input performs conversion."""
        sql_query = "SELECT id, name FROM customers"
        result = to_pyspark(sql_query)
        
        # Verify PySpark output
        assert "customerDF" in result
        assert "select" in result
        assert "col(" in result  # PySpark column syntax
        assert "id" in result
        assert "name" in result
    
    def test_to_pyspark_with_scala_input_conversion(self):
        """Test to_pyspark() with Scala input performs conversion."""
        scala_query = 'customerDF.select($"id", $"name")'
        result = to_pyspark(scala_query)
        
        # Verify PySpark output
        assert "select" in result
        assert "col(" in result  # PySpark column syntax
        assert "id" in result
        assert "name" in result
    
    def test_to_pyspark_with_pyspark_input_passthrough(self):
        """Test to_pyspark() with PySpark input returns unchanged (passthrough)."""
        pyspark_query = 'customerDF.select(col("id"), col("name")).filter(col("status") == "active")'
        result = to_pyspark(pyspark_query)
        assert result == pyspark_query
    
    def test_to_pyspark_with_sql_where(self):
        """Test to_pyspark() converts SQL WHERE to PySpark filter."""
        sql_query = "SELECT id, name FROM customers WHERE status = 'active'"
        result = to_pyspark(sql_query)
        
        assert "customerDF" in result
        assert "filter" in result
        assert "status" in result
        assert "active" in result
        assert "==" in result  # PySpark equality operator
    
    def test_to_pyspark_with_scala_filter(self):
        """Test to_pyspark() converts Scala filter to PySpark filter."""
        scala_query = 'customerDF.select($"id").filter($"status" === "active")'
        result = to_pyspark(scala_query)
        
        assert "filter" in result
        assert "status" in result
        assert "active" in result
        assert "==" in result  # PySpark equality operator
    
    def test_to_pyspark_with_sql_join(self):
        """Test to_pyspark() converts SQL JOIN to PySpark join."""
        sql_query = """
        SELECT c.id, o.order_id
        FROM customers c
        JOIN orders o ON c.id = o.customer_id
        """
        result = to_pyspark(sql_query)
        
        assert "customerDF" in result
        assert "orderDF" in result
        assert "join" in result
    
    def test_to_pyspark_with_scala_join(self):
        """Test to_pyspark() converts Scala join to PySpark join."""
        scala_query = 'customerDF.join(orderDF, $"id" === $"customer_id")'
        result = to_pyspark(scala_query)
        
        assert "join" in result
        assert "==" in result  # PySpark equality operator


class TestErrorHandling:
    """Test error handling for all API functions."""
    
    def test_to_sql_with_empty_query_raises_detection_error(self):
        """Test to_sql() with empty query raises DetectionError."""
        with pytest.raises(DetectionError):
            to_sql("")
    
    def test_to_scala_with_empty_query_raises_detection_error(self):
        """Test to_scala() with empty query raises DetectionError."""
        with pytest.raises(DetectionError):
            to_scala("")
    
    def test_to_pyspark_with_empty_query_raises_detection_error(self):
        """Test to_pyspark() with empty query raises DetectionError."""
        with pytest.raises(DetectionError):
            to_pyspark("")
    
    def test_to_sql_with_invalid_mapping_file_raises_configuration_error(self):
        """Test to_sql() with invalid mapping file raises ConfigurationError."""
        scala_query = 'customerDF.select($"id")'
        with pytest.raises(ConfigurationError):
            to_sql(scala_query, mapping_file="nonexistent_file.yaml")
    
    def test_to_scala_with_invalid_mapping_file_raises_configuration_error(self):
        """Test to_scala() with invalid mapping file raises ConfigurationError."""
        sql_query = "SELECT id FROM customers"
        with pytest.raises(ConfigurationError):
            to_scala(sql_query, mapping_file="nonexistent_file.yaml")
    
    def test_to_pyspark_with_invalid_mapping_file_raises_configuration_error(self):
        """Test to_pyspark() with invalid mapping file raises ConfigurationError."""
        sql_query = "SELECT id FROM customers"
        with pytest.raises(ConfigurationError):
            to_pyspark(sql_query, mapping_file="nonexistent_file.yaml")
    
    def test_to_sql_with_ambiguous_input_raises_detection_error(self):
        """Test to_sql() with ambiguous input raises DetectionError."""
        ambiguous_query = "this is not a valid query"
        with pytest.raises(DetectionError):
            to_sql(ambiguous_query)
    
    def test_to_scala_with_ambiguous_input_raises_detection_error(self):
        """Test to_scala() with ambiguous input raises DetectionError."""
        ambiguous_query = "this is not a valid query"
        with pytest.raises(DetectionError):
            to_scala(ambiguous_query)
    
    def test_to_pyspark_with_ambiguous_input_raises_detection_error(self):
        """Test to_pyspark() with ambiguous input raises DetectionError."""
        ambiguous_query = "this is not a valid query"
        with pytest.raises(DetectionError):
            to_pyspark(ambiguous_query)
    
    def test_to_sql_with_invalid_scala_syntax_raises_parse_error(self):
        """Test to_sql() with invalid Scala syntax raises ParseError."""
        invalid_scala = 'customerDF.invalid_method($"id")'
        with pytest.raises((ParseError, DetectionError)):
            to_sql(invalid_scala)
    
    def test_to_scala_with_invalid_sql_syntax_raises_error(self):
        """Test to_scala() with invalid SQL syntax raises error."""
        invalid_sql = "SELCT id FORM customers"  # Typos
        with pytest.raises((ParseError, DetectionError)):
            to_scala(invalid_sql)
    
    def test_to_pyspark_with_invalid_sql_syntax_raises_error(self):
        """Test to_pyspark() with invalid SQL syntax raises error."""
        invalid_sql = "SELCT id FORM customers"  # Typos
        with pytest.raises((ParseError, DetectionError)):
            to_pyspark(invalid_sql)


class TestComplexConversions:
    """Test complex queries with multiple operations."""
    
    def test_to_sql_with_complex_scala_chain(self):
        """Test to_sql() with complex Scala method chain."""
        scala_query = '''
        customerDF
          .select($"id", $"name", $"status")
          .filter($"status" === "active")
          .orderBy($"name")
        '''
        result = to_sql(scala_query)
        
        assert "SELECT" in result.upper()
        assert "WHERE" in result.upper()
        assert "ORDER BY" in result.upper()
        assert "id" in result
        assert "name" in result
        assert "status" in result
        assert "active" in result
    
    def test_to_scala_with_complex_sql_query(self):
        """Test to_scala() with complex SQL query."""
        sql_query = """
        SELECT id, name, status
        FROM customers
        WHERE status = 'active'
        ORDER BY name ASC
        """
        result = to_scala(sql_query)
        
        assert "customerDF" in result
        assert "select" in result
        assert "filter" in result
        assert "orderBy" in result
        assert "id" in result
        assert "name" in result
        assert "status" in result
    
    def test_to_pyspark_with_complex_sql_query(self):
        """Test to_pyspark() with complex SQL query."""
        sql_query = """
        SELECT id, name, status
        FROM customers
        WHERE status = 'active'
        ORDER BY name ASC
        """
        result = to_pyspark(sql_query)
        
        assert "customerDF" in result
        assert "select" in result
        assert "filter" in result
        assert "orderBy" in result
        assert "col(" in result
        assert "id" in result
        assert "name" in result
        assert "status" in result
    
    def test_to_sql_with_multiple_joins(self):
        """Test to_sql() with multiple joins."""
        scala_query = '''
        customerDF
          .join(orderDF, $"id" === $"customer_id")
          .join(productDF, $"product_id" === $"product_id")
        '''
        result = to_sql(scala_query)
        
        assert "JOIN" in result.upper()
        assert "customers" in result.lower()
        assert "orders" in result.lower()
        assert "products" in result.lower()
    
    def test_to_scala_with_group_by(self):
        """Test to_scala() with GROUP BY."""
        sql_query = """
        SELECT customer_id, COUNT(*) as order_count
        FROM orders
        GROUP BY customer_id
        """
        result = to_scala(sql_query)
        
        assert "orderDF" in result
        assert "groupBy" in result
        assert "customer_id" in result
    
    def test_to_pyspark_with_group_by(self):
        """Test to_pyspark() with GROUP BY."""
        sql_query = """
        SELECT customer_id, COUNT(*) as order_count
        FROM orders
        GROUP BY customer_id
        """
        result = to_pyspark(sql_query)
        
        assert "orderDF" in result
        assert "groupBy" in result
        assert "customer_id" in result


class TestTableMappings:
    """Test table mapping functionality across all functions."""
    
    def test_to_sql_uses_reverse_table_mappings(self):
        """Test to_sql() correctly maps DataFrame names to SQL table names."""
        scala_query = 'customerDF.select($"id")'
        result = to_sql(scala_query)
        
        # Should map customerDF back to customers table
        assert "customers" in result.lower()
        assert "customerDF" not in result
    
    def test_to_scala_uses_forward_table_mappings(self):
        """Test to_scala() correctly maps SQL table names to DataFrame names."""
        sql_query = "SELECT id FROM customers"
        result = to_scala(sql_query)
        
        # Should map customers to customerDF
        assert "customerDF" in result
        assert "customers" not in result.lower() or "FROM customers" not in result
    
    def test_to_pyspark_uses_forward_table_mappings(self):
        """Test to_pyspark() correctly maps SQL table names to DataFrame names."""
        sql_query = "SELECT id FROM customers"
        result = to_pyspark(sql_query)
        
        # Should map customers to customerDF
        assert "customerDF" in result
        assert "customers" not in result.lower() or "FROM customers" not in result
    
    def test_to_sql_with_multiple_tables(self):
        """Test to_sql() with multiple table mappings."""
        scala_query = 'customerDF.join(orderDF, $"id" === $"customer_id").join(productDF, $"product_id" === $"id")'
        result = to_sql(scala_query)
        
        # Should map all DataFrames to SQL table names
        assert "customers" in result.lower()
        assert "orders" in result.lower()
        assert "products" in result.lower()
    
    def test_to_scala_with_multiple_tables(self):
        """Test to_scala() with multiple table mappings."""
        sql_query = """
        SELECT c.id, o.order_id, p.product_name
        FROM customers c
        JOIN orders o ON c.id = o.customer_id
        JOIN products p ON o.product_id = p.id
        """
        result = to_scala(sql_query)
        
        # Should map all SQL tables to DataFrames
        assert "customerDF" in result
        assert "orderDF" in result
        assert "productDF" in result
