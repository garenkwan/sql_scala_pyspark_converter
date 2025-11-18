"""
Integration tests for all components through the public API.

This test module validates that all parsers, generators, and the language
detector work correctly through the public API functions (to_sql, to_scala, to_pyspark).
"""

import pytest
from sql_scala_pyspark_converter.api import to_sql, to_scala, to_pyspark, detect_language
from sql_scala_pyspark_converter.exceptions import (
    DetectionError,
    ParseError,
    MappingError,
    ConfigurationError,
    UnsupportedOperationError
)


class TestLanguageDetector:
    """Test language detection through the API."""
    
    def test_detect_sql_query(self):
        """Test detection of SQL queries."""
        sql_query = "SELECT id, name FROM customers WHERE status = 'active'"
        assert detect_language(sql_query) == "sql"
    
    def test_detect_scala_query(self):
        """Test detection of Scala Spark queries."""
        scala_query = 'customerDF.select($"id", $"name").filter($"status" === "active")'
        assert detect_language(scala_query) == "scala"
    
    def test_detect_pyspark_query(self):
        """Test detection of PySpark queries."""
        pyspark_query = 'customer_df.select(col("id"), col("name")).filter(col("status") == "active")'
        assert detect_language(pyspark_query) == "pyspark"
    
    def test_detect_empty_query_raises_error(self):
        """Test that empty queries raise DetectionError."""
        with pytest.raises(DetectionError):
            detect_language("")
    
    def test_detect_invalid_query_raises_error(self):
        """Test that invalid queries raise DetectionError."""
        with pytest.raises(DetectionError):
            detect_language("this is not a valid query")


class TestSQLParser:
    """Test SQL parser through the API."""
    
    def test_sql_to_scala_simple_select(self):
        """Test parsing simple SQL SELECT and converting to Scala."""
        sql_query = "SELECT id, name FROM customers"
        result = to_scala(sql_query)
        assert "customerDF" in result
        assert "select" in result
        assert "id" in result
        assert "name" in result
    
    def test_sql_to_pyspark_simple_select(self):
        """Test parsing simple SQL SELECT and converting to PySpark."""
        sql_query = "SELECT id, name FROM customers"
        result = to_pyspark(sql_query)
        assert "customerDF" in result or "customer_df" in result
        assert "select" in result
        assert "id" in result
        assert "name" in result
    
    def test_sql_to_scala_with_where(self):
        """Test parsing SQL with WHERE clause."""
        sql_query = "SELECT id, name FROM customers WHERE status = 'active'"
        result = to_scala(sql_query)
        assert "customerDF" in result
        assert "filter" in result or "where" in result
        assert "status" in result
        assert "active" in result
    
    def test_sql_to_pyspark_with_where(self):
        """Test parsing SQL with WHERE clause."""
        sql_query = "SELECT id, name FROM customers WHERE status = 'active'"
        result = to_pyspark(sql_query)
        assert "customerDF" in result or "customer_df" in result
        assert "filter" in result or "where" in result
        assert "status" in result
        assert "active" in result
    
    def test_sql_to_scala_with_join(self):
        """Test parsing SQL with JOIN."""
        sql_query = """
        SELECT c.id, c.name, o.order_id
        FROM customers c
        JOIN orders o ON c.id = o.customer_id
        """
        result = to_scala(sql_query)
        assert "customerDF" in result
        assert "orderDF" in result
        assert "join" in result
    
    def test_sql_to_pyspark_with_join(self):
        """Test parsing SQL with JOIN."""
        sql_query = """
        SELECT c.id, c.name, o.order_id
        FROM customers c
        JOIN orders o ON c.id = o.customer_id
        """
        result = to_pyspark(sql_query)
        assert "customerDF" in result or "customer_df" in result
        assert "orderDF" in result or "order_df" in result
        assert "join" in result


class TestScalaParser:
    """Test Scala parser through the API."""
    
    def test_scala_to_sql_simple_select(self):
        """Test parsing simple Scala select and converting to SQL."""
        scala_query = 'customerDF.select($"id", $"name")'
        result = to_sql(scala_query)
        assert "SELECT" in result.upper()
        assert "id" in result
        assert "name" in result
        assert "customers" in result.lower()
    
    def test_scala_to_pyspark_simple_select(self):
        """Test parsing simple Scala select and converting to PySpark."""
        scala_query = 'customerDF.select($"id", $"name")'
        result = to_pyspark(scala_query)
        assert "select" in result
        assert "id" in result
        assert "name" in result
        assert "col(" in result
    
    def test_scala_to_sql_with_filter(self):
        """Test parsing Scala with filter."""
        scala_query = 'customerDF.select($"id", $"name").filter($"status" === "active")'
        result = to_sql(scala_query)
        assert "SELECT" in result.upper()
        assert "WHERE" in result.upper()
        assert "status" in result
        assert "active" in result
    
    def test_scala_to_pyspark_with_filter(self):
        """Test parsing Scala with filter."""
        scala_query = 'customerDF.select($"id", $"name").filter($"status" === "active")'
        result = to_pyspark(scala_query)
        assert "filter" in result
        assert "status" in result
        assert "active" in result
        assert "==" in result
    
    def test_scala_to_sql_with_join(self):
        """Test parsing Scala with join."""
        scala_query = 'customerDF.join(orderDF, $"id" === $"customer_id")'
        result = to_sql(scala_query)
        assert "JOIN" in result.upper()
        assert "customers" in result.lower()
        assert "orders" in result.lower()


class TestPySparkParser:
    """Test PySpark parser through the API."""
    
    def test_pyspark_to_sql_simple_select(self):
        """Test parsing simple PySpark select and converting to SQL."""
        pyspark_query = 'customerDF.select(col("id"), col("name"))'
        result = to_sql(pyspark_query)
        assert "SELECT" in result.upper()
        assert "id" in result
        assert "name" in result
        assert "customers" in result.lower()
    
    def test_pyspark_to_scala_simple_select(self):
        """Test parsing simple PySpark select and converting to Scala."""
        pyspark_query = 'customerDF.select(col("id"), col("name"))'
        result = to_scala(pyspark_query)
        assert "select" in result
        assert "id" in result
        assert "name" in result
        assert "$" in result
    
    def test_pyspark_to_sql_with_filter(self):
        """Test parsing PySpark with filter."""
        pyspark_query = 'customerDF.select(col("id"), col("name")).filter(col("status") == "active")'
        result = to_sql(pyspark_query)
        assert "SELECT" in result.upper()
        assert "WHERE" in result.upper()
        assert "status" in result
        assert "active" in result
    
    def test_pyspark_to_scala_with_filter(self):
        """Test parsing PySpark with filter."""
        pyspark_query = 'customerDF.select(col("id"), col("name")).filter(col("status") == "active")'
        result = to_scala(pyspark_query)
        assert "filter" in result
        assert "status" in result
        assert "active" in result
        assert "===" in result
    
    def test_pyspark_to_sql_with_join(self):
        """Test parsing PySpark with join."""
        pyspark_query = 'customerDF.join(orderDF, col("id") == col("customer_id"))'
        result = to_sql(pyspark_query)
        assert "JOIN" in result.upper()
        assert "customers" in result.lower()
        assert "orders" in result.lower()


class TestSQLGenerator:
    """Test SQL generator through the API."""
    
    def test_scala_to_sql_generates_valid_sql(self):
        """Test that Scala to SQL generates valid SQL syntax."""
        scala_query = 'customerDF.select($"id", $"name")'
        result = to_sql(scala_query)
        # Should have SELECT and FROM
        assert "SELECT" in result.upper()
        assert "FROM" in result.upper()
    
    def test_pyspark_to_sql_generates_valid_sql(self):
        """Test that PySpark to SQL generates valid SQL syntax."""
        pyspark_query = 'customerDF.select(col("id"), col("name"))'
        result = to_sql(pyspark_query)
        # Should have SELECT and FROM
        assert "SELECT" in result.upper()
        assert "FROM" in result.upper()
    
    def test_sql_generator_uses_table_mappings(self):
        """Test that SQL generator uses table mappings correctly."""
        scala_query = 'customerDF.select($"id")'
        result = to_sql(scala_query)
        # Should map customerDF back to customers table
        assert "customers" in result.lower()


class TestScalaGenerator:
    """Test Scala generator through the API."""
    
    def test_sql_to_scala_generates_valid_scala(self):
        """Test that SQL to Scala generates valid Scala syntax."""
        sql_query = "SELECT id, name FROM customers"
        result = to_scala(sql_query)
        # Should have DataFrame reference and select method
        assert "DF" in result or "df" in result
        assert "select" in result
        assert "$" in result  # Scala column syntax
    
    def test_pyspark_to_scala_generates_valid_scala(self):
        """Test that PySpark to Scala generates valid Scala syntax."""
        pyspark_query = 'customerDF.select(col("id"), col("name"))'
        result = to_scala(pyspark_query)
        # Should have DataFrame reference and select method
        assert "select" in result
        assert "$" in result  # Scala column syntax
    
    def test_scala_generator_uses_table_mappings(self):
        """Test that Scala generator uses table mappings correctly."""
        sql_query = "SELECT id FROM customers"
        result = to_scala(sql_query)
        # Should map customers to customerDF
        assert "customerDF" in result


class TestPySparkGenerator:
    """Test PySpark generator through the API."""
    
    def test_sql_to_pyspark_generates_valid_pyspark(self):
        """Test that SQL to PySpark generates valid PySpark syntax."""
        sql_query = "SELECT id, name FROM customers"
        result = to_pyspark(sql_query)
        # Should have DataFrame reference and select method
        assert "DF" in result or "df" in result
        assert "select" in result
        assert "col(" in result  # PySpark column syntax
    
    def test_scala_to_pyspark_generates_valid_pyspark(self):
        """Test that Scala to PySpark generates valid PySpark syntax."""
        scala_query = 'customerDF.select($"id", $"name")'
        result = to_pyspark(scala_query)
        # Should have DataFrame reference and select method
        assert "select" in result
        assert "col(" in result  # PySpark column syntax
    
    def test_pyspark_generator_uses_table_mappings(self):
        """Test that PySpark generator uses table mappings correctly."""
        sql_query = "SELECT id FROM customers"
        result = to_pyspark(sql_query)
        # Should map customers to customerDF
        assert "customerDF" in result


class TestPassthrough:
    """Test that same-language conversions return input unchanged."""
    
    def test_sql_to_sql_passthrough(self):
        """Test that SQL input to to_sql returns unchanged."""
        sql_query = "SELECT id, name FROM customers WHERE status = 'active'"
        result = to_sql(sql_query)
        assert result == sql_query
    
    def test_scala_to_scala_passthrough(self):
        """Test that Scala input to to_scala returns unchanged."""
        scala_query = 'customerDF.select($"id", $"name").filter($"status" === "active")'
        result = to_scala(scala_query)
        assert result == scala_query
    
    def test_pyspark_to_pyspark_passthrough(self):
        """Test that PySpark input to to_pyspark returns unchanged."""
        pyspark_query = 'customerDF.select(col("id"), col("name")).filter(col("status") == "active")'
        result = to_pyspark(pyspark_query)
        assert result == pyspark_query


class TestErrorHandling:
    """Test error handling and exception propagation through the API."""
    
    def test_missing_table_mapping_handled_gracefully(self):
        """Test that missing table mappings are handled gracefully."""
        # Use a Scala DataFrame that doesn't exist in table_mappings.yaml
        # The system should handle this gracefully by using the DataFrame name as-is
        scala_query = 'nonexistentDF.select($"id")'
        result = to_sql(scala_query)
        # Should not raise an error, but use the DataFrame name as table name
        assert "SELECT" in result.upper()
        assert "id" in result
        assert "nonexistentDF" in result or "nonexistent" in result.lower()
    
    def test_invalid_mapping_file_raises_error(self):
        """Test that invalid mapping file raises ConfigurationError."""
        sql_query = "SELECT id FROM customers"
        with pytest.raises(ConfigurationError):
            to_scala(sql_query, mapping_file="nonexistent_file.yaml")
    
    def test_empty_query_raises_detection_error(self):
        """Test that empty queries raise DetectionError."""
        with pytest.raises(DetectionError):
            to_sql("")
    
    def test_invalid_sql_syntax_raises_parse_error(self):
        """Test that invalid SQL syntax raises ParseError."""
        invalid_sql = "SELCT id FORM customers"  # Typos
        # This might raise DetectionError or ParseError depending on implementation
        with pytest.raises((DetectionError, ParseError)):
            to_scala(invalid_sql)


class TestComplexQueries:
    """Test complex queries with multiple operations."""
    
    def test_sql_with_multiple_joins(self):
        """Test SQL query with multiple joins."""
        sql_query = """
        SELECT c.id, c.name, o.order_id, p.product_name
        FROM customers c
        JOIN orders o ON c.id = o.customer_id
        JOIN products p ON o.product_id = p.id
        """
        # Should not raise errors
        scala_result = to_scala(sql_query)
        assert "join" in scala_result.lower()
        
        pyspark_result = to_pyspark(sql_query)
        assert "join" in pyspark_result.lower()
    
    def test_sql_with_group_by(self):
        """Test SQL query with GROUP BY."""
        sql_query = """
        SELECT customer_id, COUNT(*) as order_count
        FROM orders
        GROUP BY customer_id
        """
        # Should not raise errors
        scala_result = to_scala(sql_query)
        assert "groupBy" in scala_result or "group" in scala_result.lower()
        
        pyspark_result = to_pyspark(sql_query)
        assert "groupBy" in pyspark_result or "group" in pyspark_result.lower()
    
    def test_sql_with_order_by(self):
        """Test SQL query with ORDER BY."""
        sql_query = """
        SELECT id, name
        FROM customers
        ORDER BY name ASC
        """
        # Should not raise errors
        scala_result = to_scala(sql_query)
        assert "orderBy" in scala_result or "order" in scala_result.lower()
        
        pyspark_result = to_pyspark(sql_query)
        assert "orderBy" in pyspark_result or "order" in pyspark_result.lower()
    
    def test_scala_complex_chain(self):
        """Test complex Scala method chain."""
        scala_query = '''
        customerDF
          .select($"id", $"name", $"status")
          .filter($"status" === "active")
          .orderBy($"name")
        '''
        # Should not raise errors
        sql_result = to_sql(scala_query)
        assert "SELECT" in sql_result.upper()
        assert "WHERE" in sql_result.upper()
        assert "ORDER BY" in sql_result.upper()
        
        pyspark_result = to_pyspark(scala_query)
        assert "select" in pyspark_result
        assert "filter" in pyspark_result
        assert "orderBy" in pyspark_result
    
    def test_pyspark_complex_chain(self):
        """Test complex PySpark method chain."""
        pyspark_query = '''
        customerDF\
          .select(col("id"), col("name"), col("status"))\
          .filter(col("status") == "active")\
          .orderBy(col("name"))
        '''
        # Should not raise errors
        sql_result = to_sql(pyspark_query)
        assert "SELECT" in sql_result.upper()
        assert "WHERE" in sql_result.upper()
        assert "ORDER BY" in sql_result.upper()
        
        scala_result = to_scala(pyspark_query)
        assert "select" in scala_result
        assert "filter" in scala_result
        assert "orderBy" in scala_result
