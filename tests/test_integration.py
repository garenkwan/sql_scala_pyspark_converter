"""
End-to-end integration tests for complete conversion workflows.

This module tests complex queries with multiple operations including:
- Multiple JOINs
- GROUP BY with aggregations
- ORDER BY clauses
- Error propagation through the full stack
- Complete conversion workflows across all language pairs
"""

import pytest
from sql_scala_pyspark_converter.api import to_sql, to_scala, to_pyspark
from sql_scala_pyspark_converter.exceptions import (
    DetectionError,
    ParseError,
    MappingError,
    ConfigurationError,
    UnsupportedOperationError,
    ConverterError
)


class TestMultipleJoins:
    """Test queries with multiple JOIN operations."""
    
    def test_sql_to_scala_with_three_joins(self):
        """Test SQL to Scala conversion with three table joins."""
        sql_query = """
        SELECT c.id, c.name, o.order_id, oi.quantity, p.product_name
        FROM customers c
        JOIN orders o ON c.id = o.customer_id
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN products p ON oi.product_id = p.id
        WHERE c.status = 'active'
        """
        result = to_scala(sql_query)
        
        # Verify all DataFrames are present
        assert "customerDF" in result
        assert "orderDF" in result
        assert "orderItemDF" in result
        assert "productDF" in result
        
        # Verify join operations
        assert result.count("join") >= 3 or result.count("Join") >= 3
        
        # Verify filter is present
        assert "filter" in result
        assert "status" in result
        assert "active" in result
    
    def test_sql_to_pyspark_with_three_joins(self):
        """Test SQL to PySpark conversion with three table joins."""
        sql_query = """
        SELECT c.id, c.name, o.order_id, oi.quantity, p.product_name
        FROM customers c
        JOIN orders o ON c.id = o.customer_id
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN products p ON oi.product_id = p.id
        WHERE c.status = 'active'
        """
        result = to_pyspark(sql_query)
        
        # Verify all DataFrames are present
        assert "customerDF" in result
        assert "orderDF" in result
        assert "orderItemDF" in result
        assert "productDF" in result
        
        # Verify join operations
        assert result.count("join") >= 3 or result.count("Join") >= 3
        
        # Verify filter is present
        assert "filter" in result
        assert "status" in result
        assert "active" in result
    
    def test_scala_to_sql_with_multiple_joins(self):
        """Test Scala to SQL conversion with multiple joins."""
        scala_query = '''
        customerDF
          .join(orderDF, $"id" === $"customer_id")
          .join(productDF, $"product_id" === $"id")
          .select($"customer_name", $"order_id", $"product_name")
        '''
        result = to_sql(scala_query)
        
        # Verify SQL structure
        assert "SELECT" in result.upper()
        assert "FROM" in result.upper()
        assert "JOIN" in result.upper()
        
        # Verify table names are mapped correctly
        assert "customers" in result.lower()
        assert "orders" in result.lower()
        assert "products" in result.lower()
        
        # Verify multiple joins
        assert result.upper().count("JOIN") >= 2
    
    def test_pyspark_to_sql_with_multiple_joins(self):
        """Test PySpark to SQL conversion with multiple joins."""
        pyspark_query = '''
        customerDF\
          .join(orderDF, col("id") == col("customer_id"))\
          .join(productDF, col("product_id") == col("id"))\
          .select(col("customer_name"), col("order_id"), col("product_name"))
        '''
        result = to_sql(pyspark_query)
        
        # Verify SQL structure
        assert "SELECT" in result.upper()
        assert "FROM" in result.upper()
        assert "JOIN" in result.upper()
        
        # Verify table names are mapped correctly
        assert "customers" in result.lower()
        assert "orders" in result.lower()
        assert "products" in result.lower()
        
        # Verify multiple joins
        assert result.upper().count("JOIN") >= 2
    
    def test_left_join_conversion_sql_to_scala(self):
        """Test LEFT JOIN conversion from SQL to Scala."""
        sql_query = """
        SELECT c.id, o.order_id
        FROM customers c
        LEFT JOIN orders o ON c.id = o.customer_id
        """
        result = to_scala(sql_query)
        
        assert "customerDF" in result
        assert "orderDF" in result
        assert "join" in result.lower()
    
    def test_left_join_conversion_sql_to_pyspark(self):
        """Test LEFT JOIN conversion from SQL to PySpark."""
        sql_query = """
        SELECT c.id, o.order_id
        FROM customers c
        LEFT JOIN orders o ON c.id = o.customer_id
        """
        result = to_pyspark(sql_query)
        
        assert "customerDF" in result
        assert "orderDF" in result
        assert "join" in result.lower()


class TestGroupByAggregations:
    """Test queries with GROUP BY and aggregation functions."""
    
    def test_sql_to_scala_with_group_by_count(self):
        """Test SQL to Scala conversion with GROUP BY and COUNT."""
        sql_query = """
        SELECT customer_id, COUNT(*) as order_count
        FROM orders
        GROUP BY customer_id
        """
        result = to_scala(sql_query)
        
        assert "orderDF" in result
        assert "groupBy" in result
        assert "customer_id" in result
    
    def test_sql_to_pyspark_with_group_by_count(self):
        """Test SQL to PySpark conversion with GROUP BY and COUNT."""
        sql_query = """
        SELECT customer_id, COUNT(*) as order_count
        FROM orders
        GROUP BY customer_id
        """
        result = to_pyspark(sql_query)
        
        assert "orderDF" in result
        assert "groupBy" in result
        assert "customer_id" in result
    
    def test_sql_to_scala_with_multiple_aggregations(self):
        """Test SQL to Scala conversion with multiple aggregation functions."""
        sql_query = """
        SELECT customer_id, 
               COUNT(*) as order_count,
               SUM(total_amount) as total_spent,
               AVG(total_amount) as avg_order_value
        FROM orders
        GROUP BY customer_id
        """
        result = to_scala(sql_query)
        
        assert "orderDF" in result
        assert "groupBy" in result
        assert "customer_id" in result
    
    def test_sql_to_pyspark_with_multiple_aggregations(self):
        """Test SQL to PySpark conversion with multiple aggregation functions."""
        sql_query = """
        SELECT customer_id, 
               COUNT(*) as order_count,
               SUM(total_amount) as total_spent,
               AVG(total_amount) as avg_order_value
        FROM orders
        GROUP BY customer_id
        """
        result = to_pyspark(sql_query)
        
        assert "orderDF" in result
        assert "groupBy" in result
        assert "customer_id" in result
    
    def test_scala_to_sql_with_group_by(self):
        """Test Scala to SQL conversion with groupBy."""
        scala_query = '''
        orderDF
          .groupBy($"customer_id")
          .count()
        '''
        result = to_sql(scala_query)
        
        assert "SELECT" in result.upper()
        assert "FROM" in result.upper()
        assert "GROUP BY" in result.upper()
        assert "orders" in result.lower()
        assert "customer_id" in result
    
    def test_pyspark_to_sql_with_group_by(self):
        """Test PySpark to SQL conversion with groupBy."""
        pyspark_query = '''
        orderDF\
          .groupBy(col("customer_id"))\
          .count()
        '''
        result = to_sql(pyspark_query)
        
        assert "SELECT" in result.upper()
        assert "FROM" in result.upper()
        assert "GROUP BY" in result.upper()
        assert "orders" in result.lower()
        assert "customer_id" in result
    
    def test_group_by_with_having_clause(self):
        """Test GROUP BY with HAVING clause conversion."""
        sql_query = """
        SELECT customer_id, COUNT(*) as order_count
        FROM orders
        GROUP BY customer_id
        HAVING COUNT(*) > 5
        """
        # Should not raise errors
        result = to_scala(sql_query)
        assert "orderDF" in result
        assert "groupBy" in result


class TestOrderBy:
    """Test queries with ORDER BY clauses."""
    
    def test_sql_to_scala_with_order_by_asc(self):
        """Test SQL to Scala conversion with ORDER BY ASC."""
        sql_query = """
        SELECT id, name, created_at
        FROM customers
        ORDER BY name ASC
        """
        result = to_scala(sql_query)
        
        assert "customerDF" in result
        assert "orderBy" in result
        assert "name" in result
    
    def test_sql_to_pyspark_with_order_by_asc(self):
        """Test SQL to PySpark conversion with ORDER BY ASC."""
        sql_query = """
        SELECT id, name, created_at
        FROM customers
        ORDER BY name ASC
        """
        result = to_pyspark(sql_query)
        
        assert "customerDF" in result
        assert "orderBy" in result
        assert "name" in result
    
    def test_sql_to_scala_with_order_by_desc(self):
        """Test SQL to Scala conversion with ORDER BY DESC."""
        sql_query = """
        SELECT id, name, created_at
        FROM customers
        ORDER BY created_at DESC
        """
        result = to_scala(sql_query)
        
        assert "customerDF" in result
        assert "orderBy" in result
        assert "created_at" in result
    
    def test_sql_to_pyspark_with_order_by_desc(self):
        """Test SQL to PySpark conversion with ORDER BY DESC."""
        sql_query = """
        SELECT id, name, created_at
        FROM customers
        ORDER BY created_at DESC
        """
        result = to_pyspark(sql_query)
        
        assert "customerDF" in result
        assert "orderBy" in result
        assert "created_at" in result
    
    def test_sql_to_scala_with_multiple_order_by(self):
        """Test SQL to Scala conversion with multiple ORDER BY columns."""
        sql_query = """
        SELECT id, name, status, created_at
        FROM customers
        ORDER BY status ASC, created_at DESC
        """
        result = to_scala(sql_query)
        
        assert "customerDF" in result
        assert "orderBy" in result
        assert "status" in result
        assert "created_at" in result
    
    def test_sql_to_pyspark_with_multiple_order_by(self):
        """Test SQL to PySpark conversion with multiple ORDER BY columns."""
        sql_query = """
        SELECT id, name, status, created_at
        FROM customers
        ORDER BY status ASC, created_at DESC
        """
        result = to_pyspark(sql_query)
        
        assert "customerDF" in result
        assert "orderBy" in result
        assert "status" in result
        assert "created_at" in result
    
    def test_scala_to_sql_with_order_by(self):
        """Test Scala to SQL conversion with orderBy."""
        scala_query = '''
        customerDF
          .select($"id", $"name", $"created_at")
          .orderBy($"name".asc)
        '''
        result = to_sql(scala_query)
        
        assert "SELECT" in result.upper()
        assert "ORDER BY" in result.upper()
        assert "name" in result
    
    def test_pyspark_to_sql_with_order_by(self):
        """Test PySpark to SQL conversion with orderBy."""
        pyspark_query = '''
        customerDF\
          .select(col("id"), col("name"), col("created_at"))\
          .orderBy(col("name").asc())
        '''
        result = to_sql(pyspark_query)
        
        assert "SELECT" in result.upper()
        assert "ORDER BY" in result.upper()
        assert "name" in result


class TestComplexWorkflows:
    """Test complete conversion workflows with multiple operations combined."""
    
    def test_sql_to_scala_complex_query(self):
        """Test SQL to Scala with joins, filters, group by, and order by."""
        sql_query = """
        SELECT c.id, c.name, COUNT(o.order_id) as order_count
        FROM customers c
        JOIN orders o ON c.id = o.customer_id
        WHERE c.status = 'active' AND o.order_date >= '2024-01-01'
        GROUP BY c.id, c.name
        ORDER BY order_count DESC
        """
        result = to_scala(sql_query)
        
        # Verify all components are present
        assert "customerDF" in result
        assert "orderDF" in result
        assert "join" in result.lower()
        assert "filter" in result or "where" in result.lower()
        assert "groupBy" in result
        assert "orderBy" in result
    
    def test_sql_to_pyspark_complex_query(self):
        """Test SQL to PySpark with joins, filters, group by, and order by."""
        sql_query = """
        SELECT c.id, c.name, COUNT(o.order_id) as order_count
        FROM customers c
        JOIN orders o ON c.id = o.customer_id
        WHERE c.status = 'active' AND o.order_date >= '2024-01-01'
        GROUP BY c.id, c.name
        ORDER BY order_count DESC
        """
        result = to_pyspark(sql_query)
        
        # Verify all components are present
        assert "customerDF" in result
        assert "orderDF" in result
        assert "join" in result.lower()
        assert "filter" in result or "where" in result.lower()
        assert "groupBy" in result
        assert "orderBy" in result
    
    def test_scala_to_sql_complex_chain(self):
        """Test Scala to SQL with complex method chain."""
        scala_query = '''
        customerDF
          .join(orderDF, $"id" === $"customer_id")
          .filter($"status" === "active" && $"order_date" >= "2024-01-01")
          .groupBy($"customer_id", $"customer_name")
          .count()
          .orderBy($"count".desc)
        '''
        result = to_sql(scala_query)
        
        # Verify SQL structure
        assert "SELECT" in result.upper()
        assert "FROM" in result.upper()
        assert "JOIN" in result.upper()
        assert "WHERE" in result.upper()
        assert "GROUP BY" in result.upper()
        assert "ORDER BY" in result.upper()
    
    def test_pyspark_to_sql_complex_chain(self):
        """Test PySpark to SQL with complex method chain."""
        pyspark_query = '''
        customerDF\
          .join(orderDF, col("id") == col("customer_id"))\
          .filter((col("status") == "active") & (col("order_date") >= "2024-01-01"))\
          .groupBy(col("customer_id"), col("customer_name"))\
          .count()\
          .orderBy(col("count").desc())
        '''
        result = to_sql(pyspark_query)
        
        # Verify SQL structure
        assert "SELECT" in result.upper()
        assert "FROM" in result.upper()
        assert "JOIN" in result.upper()
        assert "WHERE" in result.upper()
        assert "GROUP BY" in result.upper()
        assert "ORDER BY" in result.upper()
    
    def test_sql_to_scala_preserves_semantics(self):
        """Test that SQL to Scala conversion preserves query semantics."""
        original_sql = "SELECT id, name, status FROM customers WHERE status = 'active' ORDER BY name ASC"
        
        # Convert to Scala
        scala_result = to_scala(original_sql)
        
        # Verify all key components are present
        assert "customerDF" in scala_result
        assert "select" in scala_result
        assert "filter" in scala_result
        assert "orderBy" in scala_result
        assert "id" in scala_result
        assert "name" in scala_result
        assert "status" in scala_result
        assert "active" in scala_result
    
    def test_sql_to_pyspark_preserves_semantics(self):
        """Test that SQL to PySpark conversion preserves query semantics."""
        original_sql = "SELECT id, name, status FROM customers WHERE status = 'active' ORDER BY name ASC"
        
        # Convert to PySpark
        pyspark_result = to_pyspark(original_sql)
        
        # Verify all key components are present
        assert "customerDF" in pyspark_result
        assert "select" in pyspark_result
        assert "filter" in pyspark_result
        assert "orderBy" in pyspark_result
        assert "col(" in pyspark_result
        assert "id" in pyspark_result
        assert "name" in pyspark_result
        assert "status" in pyspark_result
        assert "active" in pyspark_result
    
    def test_scala_to_pyspark_preserves_semantics(self):
        """Test that Scala to PySpark conversion preserves query semantics."""
        original_scala = 'customerDF.select($"id", $"name").filter($"status" === "active")'
        
        # Convert to PySpark
        pyspark_result = to_pyspark(original_scala)
        
        # Verify all key components are present
        assert "customerDF" in pyspark_result
        assert "select" in pyspark_result
        assert "filter" in pyspark_result
        assert "col(" in pyspark_result
        assert "id" in pyspark_result
        assert "name" in pyspark_result
        assert "status" in pyspark_result
        assert "active" in pyspark_result


class TestErrorPropagation:
    """Test error propagation through the full stack."""
    
    def test_detection_error_propagates_to_api(self):
        """Test that DetectionError from detector propagates to API."""
        invalid_query = "this is not a valid query at all"
        
        with pytest.raises(DetectionError) as exc_info:
            to_sql(invalid_query)
        
        # Verify error message is descriptive
        assert "detect" in str(exc_info.value).lower() or "language" in str(exc_info.value).lower()
    
    def test_parse_error_propagates_to_api(self):
        """Test that ParseError from parser propagates to API."""
        # This should be detected as SQL but fail to parse
        invalid_sql = "SELECT FROM WHERE"
        
        with pytest.raises((ParseError, DetectionError)) as exc_info:
            to_scala(invalid_sql)
        
        # Error should be raised
        assert exc_info.value is not None
    
    def test_configuration_error_propagates_to_api(self):
        """Test that ConfigurationError from config manager propagates to API."""
        sql_query = "SELECT id FROM customers"
        
        with pytest.raises(ConfigurationError) as exc_info:
            to_scala(sql_query, mapping_file="nonexistent_file.yaml")
        
        # Verify error message mentions the file
        assert "nonexistent_file.yaml" in str(exc_info.value) or "file" in str(exc_info.value).lower()
    
    def test_empty_query_error_propagates(self):
        """Test that empty query error propagates through all API functions."""
        with pytest.raises(DetectionError):
            to_sql("")
        
        with pytest.raises(DetectionError):
            to_scala("")
        
        with pytest.raises(DetectionError):
            to_pyspark("")
    
    def test_whitespace_only_query_error_propagates(self):
        """Test that whitespace-only query error propagates."""
        with pytest.raises(DetectionError):
            to_sql("   \n\t  ")
        
        with pytest.raises(DetectionError):
            to_scala("   \n\t  ")
        
        with pytest.raises(DetectionError):
            to_pyspark("   \n\t  ")
    
    def test_malformed_yaml_error_propagates(self):
        """Test that malformed YAML configuration error propagates."""
        import tempfile
        import os
        
        # Create a temporary malformed YAML file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("invalid: yaml: content: [unclosed")
            temp_file = f.name
        
        try:
            sql_query = "SELECT id FROM customers"
            with pytest.raises((ConfigurationError, Exception)):
                to_scala(sql_query, mapping_file=temp_file)
        finally:
            os.unlink(temp_file)
    
    def test_error_messages_are_descriptive(self):
        """Test that error messages provide helpful information."""
        # Test detection error message
        try:
            to_sql("random text that is not a query")
        except DetectionError as e:
            error_msg = str(e).lower()
            # Should mention detection or language
            assert "detect" in error_msg or "language" in error_msg or "determine" in error_msg
        
        # Test configuration error message
        try:
            to_sql("SELECT id FROM customers", mapping_file="missing.yaml")
        except ConfigurationError as e:
            error_msg = str(e).lower()
            # Should mention file or configuration
            assert "file" in error_msg or "config" in error_msg or "missing" in error_msg
    
    def test_exception_inheritance(self):
        """Test that all custom exceptions inherit from ConverterError."""
        # All custom exceptions should be catchable with ConverterError
        try:
            to_sql("")
        except ConverterError:
            pass  # Should catch DetectionError
        
        try:
            to_sql("SELECT id FROM customers", mapping_file="missing.yaml")
        except ConverterError:
            pass  # Should catch ConfigurationError


class TestEdgeCases:
    """Test edge cases and boundary conditions."""
    
    def test_very_long_query(self):
        """Test conversion of very long queries."""
        # Create a query with many columns
        columns = ", ".join([f"col{i}" for i in range(50)])
        sql_query = f"SELECT {columns} FROM customers"
        
        # Should not raise errors
        result = to_scala(sql_query)
        assert "customerDF" in result
        assert "select" in result
    
    def test_query_with_special_characters(self):
        """Test queries with special characters in strings."""
        sql_query = """
        SELECT id, name
        FROM customers
        WHERE name = 'O''Brien' AND status = 'active'
        """
        
        # Should not raise errors
        result = to_scala(sql_query)
        assert "customerDF" in result
    
    def test_query_with_numeric_literals(self):
        """Test queries with numeric literals."""
        sql_query = """
        SELECT id, name, age
        FROM customers
        WHERE age > 18 AND age < 65
        """
        
        result = to_scala(sql_query)
        assert "customerDF" in result
        assert "filter" in result
    
    def test_query_with_null_checks(self):
        """Test queries with NULL checks."""
        sql_query = """
        SELECT id, name
        FROM customers
        WHERE email IS NOT NULL
        """
        
        # Should not raise errors
        result = to_scala(sql_query)
        assert "customerDF" in result
    
    def test_case_insensitive_sql_keywords(self):
        """Test that SQL keywords are case-insensitive."""
        sql_query_lower = "select id, name from customers where status = 'active'"
        sql_query_upper = "SELECT ID, NAME FROM CUSTOMERS WHERE STATUS = 'ACTIVE'"
        sql_query_mixed = "SeLeCt id, name FrOm customers WhErE status = 'active'"
        
        # All should be detected as SQL and converted
        result_lower = to_scala(sql_query_lower)
        result_upper = to_scala(sql_query_upper)
        result_mixed = to_scala(sql_query_mixed)
        
        # Verify all are converted (may preserve case from original)
        assert "select" in result_lower
        assert "select" in result_upper or "SELECT" in result_upper
        assert "select" in result_mixed
