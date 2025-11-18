"""
Tests for language detector.

This module tests the LanguageDetector class including:
- Detection of SQL queries (various SELECT patterns)
- Detection of Scala code (DataFrame methods, Scala syntax)
- Detection of PySpark code (DataFrame methods, Python syntax)
- DetectionError for ambiguous input
"""

import pytest
from sql_scala_pyspark_converter.detector import LanguageDetector
from sql_scala_pyspark_converter.exceptions import DetectionError


class TestSQLDetection:
    """Test detection of SQL queries with various SELECT patterns."""

    def test_detect_simple_select_query(self):
        """Test detection of simple SELECT query."""
        detector = LanguageDetector()
        query = "SELECT * FROM customers"
        assert detector.detect(query) == "sql"

    def test_detect_select_with_columns(self):
        """Test detection of SELECT query with specific columns."""
        detector = LanguageDetector()
        query = "SELECT name, age, email FROM users"
        assert detector.detect(query) == "sql"

    def test_detect_select_with_where_clause(self):
        """Test detection of SELECT query with WHERE clause."""
        detector = LanguageDetector()
        query = "SELECT * FROM orders WHERE status = 'completed'"
        assert detector.detect(query) == "sql"

    def test_detect_select_with_join(self):
        """Test detection of SELECT query with JOIN."""
        detector = LanguageDetector()
        query = """
        SELECT c.name, o.order_id
        FROM customers c
        JOIN orders o ON c.id = o.customer_id
        """
        assert detector.detect(query) == "sql"

    def test_detect_select_with_group_by(self):
        """Test detection of SELECT query with GROUP BY."""
        detector = LanguageDetector()
        query = "SELECT category, COUNT(*) FROM products GROUP BY category"
        assert detector.detect(query) == "sql"

    def test_detect_select_with_order_by(self):
        """Test detection of SELECT query with ORDER BY."""
        detector = LanguageDetector()
        query = "SELECT * FROM customers ORDER BY created_at DESC"
        assert detector.detect(query) == "sql"

    def test_detect_select_with_limit(self):
        """Test detection of SELECT query with LIMIT."""
        detector = LanguageDetector()
        query = "SELECT * FROM products LIMIT 10"
        assert detector.detect(query) == "sql"

    def test_detect_cte_query(self):
        """Test detection of query with Common Table Expression (WITH)."""
        detector = LanguageDetector()
        query = """
        WITH active_users AS (
            SELECT * FROM users WHERE status = 'active'
        )
        SELECT * FROM active_users
        """
        assert detector.detect(query) == "sql"

    def test_detect_lowercase_sql(self):
        """Test detection of SQL query with lowercase keywords."""
        detector = LanguageDetector()
        query = "select name, age from users where age > 18"
        assert detector.detect(query) == "sql"

    def test_detect_mixed_case_sql(self):
        """Test detection of SQL query with mixed case keywords."""
        detector = LanguageDetector()
        query = "Select name, age From users Where age > 18"
        assert detector.detect(query) == "sql"


class TestScalaDetection:
    """Test detection of Scala code with DataFrame methods and Scala syntax."""

    def test_detect_scala_select_with_dollar_syntax(self):
        """Test detection of Scala with $"column" syntax."""
        detector = LanguageDetector()
        query = 'df.select($"name", $"age")'
        assert detector.detect(query) == "scala"

    def test_detect_scala_filter_with_triple_equals(self):
        """Test detection of Scala with === operator."""
        detector = LanguageDetector()
        query = 'df.filter($"age" === 25)'
        assert detector.detect(query) == "scala"

    def test_detect_scala_with_logical_and(self):
        """Test detection of Scala with && operator."""
        detector = LanguageDetector()
        query = 'df.filter($"age" > 18 && $"status" === "active")'
        assert detector.detect(query) == "scala"

    def test_detect_scala_with_logical_or(self):
        """Test detection of Scala with || operator."""
        detector = LanguageDetector()
        query = 'df.filter($"status" === "active" || $"status" === "pending")'
        assert detector.detect(query) == "scala"

    def test_detect_scala_join(self):
        """Test detection of Scala with join operation."""
        detector = LanguageDetector()
        query = 'customerDF.join(orderDF, $"customer_id" === $"id")'
        assert detector.detect(query) == "scala"

    def test_detect_scala_groupby(self):
        """Test detection of Scala with groupBy operation."""
        detector = LanguageDetector()
        query = 'df.groupBy($"category").count()'
        assert detector.detect(query) == "scala"

    def test_detect_scala_orderby(self):
        """Test detection of Scala with orderBy operation."""
        detector = LanguageDetector()
        query = 'df.orderBy($"created_at".desc)'
        assert detector.detect(query) == "scala"

    def test_detect_scala_method_chain(self):
        """Test detection of Scala with method chaining."""
        detector = LanguageDetector()
        query = '''
        df.select($"name", $"age")
          .filter($"age" > 18)
          .orderBy($"name")
        '''
        assert detector.detect(query) == "scala"

    def test_detect_scala_with_as_alias(self):
        """Test detection of Scala with .as() for aliasing."""
        detector = LanguageDetector()
        query = 'df.select($"name".as("full_name"))'
        assert detector.detect(query) == "scala"

    def test_detect_scala_with_backtick_columns(self):
        """Test detection of Scala with backtick column syntax."""
        detector = LanguageDetector()
        query = 'df.select(`column name with spaces`)'
        assert detector.detect(query) == "scala"


class TestPySparkDetection:
    """Test detection of PySpark code with DataFrame methods and Python syntax."""

    def test_detect_pyspark_select_with_col(self):
        """Test detection of PySpark with col() function."""
        detector = LanguageDetector()
        query = 'df.select(col("name"), col("age"))'
        assert detector.detect(query) == "pyspark"

    def test_detect_pyspark_filter_with_double_equals(self):
        """Test detection of PySpark with == operator."""
        detector = LanguageDetector()
        query = 'df.filter(col("age") == 25)'
        assert detector.detect(query) == "pyspark"

    def test_detect_pyspark_with_logical_and(self):
        """Test detection of PySpark with & operator."""
        detector = LanguageDetector()
        query = 'df.filter((col("age") > 18) & (col("status") == "active"))'
        assert detector.detect(query) == "pyspark"

    def test_detect_pyspark_with_logical_or(self):
        """Test detection of PySpark with | operator."""
        detector = LanguageDetector()
        query = 'df.filter((col("status") == "active") | (col("status") == "pending"))'
        assert detector.detect(query) == "pyspark"

    def test_detect_pyspark_join(self):
        """Test detection of PySpark with join operation."""
        detector = LanguageDetector()
        query = 'customer_df.join(order_df, col("customer_id") == col("id"))'
        assert detector.detect(query) == "pyspark"

    def test_detect_pyspark_groupby(self):
        """Test detection of PySpark with groupBy operation."""
        detector = LanguageDetector()
        query = 'df.groupBy(col("category")).count()'
        assert detector.detect(query) == "pyspark"

    def test_detect_pyspark_orderby(self):
        """Test detection of PySpark with orderBy operation."""
        detector = LanguageDetector()
        query = 'df.orderBy(col("created_at").desc())'
        assert detector.detect(query) == "pyspark"

    def test_detect_pyspark_method_chain(self):
        """Test detection of PySpark with method chaining."""
        detector = LanguageDetector()
        query = '''
        df.select(col("name"), col("age"))
          .filter(col("age") > 18)
          .orderBy(col("name"))
        '''
        assert detector.detect(query) == "pyspark"

    def test_detect_pyspark_with_alias(self):
        """Test detection of PySpark with .alias() for column aliasing."""
        detector = LanguageDetector()
        query = 'df.select(col("name").alias("full_name"))'
        assert detector.detect(query) == "pyspark"

    def test_detect_pyspark_with_f_functions(self):
        """Test detection of PySpark with F. prefix for functions."""
        detector = LanguageDetector()
        query = 'df.select(F.upper(col("name")))'
        assert detector.detect(query) == "pyspark"

    def test_detect_pyspark_with_where(self):
        """Test detection of PySpark with where() method."""
        detector = LanguageDetector()
        query = 'df.where(col("age") > 18)'
        assert detector.detect(query) == "pyspark"


class TestDetectionErrors:
    """Test DetectionError for ambiguous or invalid input."""

    def test_empty_string_raises_detection_error(self):
        """Test that empty string raises DetectionError."""
        detector = LanguageDetector()
        with pytest.raises(DetectionError) as exc_info:
            detector.detect("")
        assert "empty" in str(exc_info.value).lower()

    def test_whitespace_only_raises_detection_error(self):
        """Test that whitespace-only string raises DetectionError."""
        detector = LanguageDetector()
        with pytest.raises(DetectionError) as exc_info:
            detector.detect("   \n\t  ")
        assert "empty" in str(exc_info.value).lower()

    def test_plain_text_raises_detection_error(self):
        """Test that plain text raises DetectionError."""
        detector = LanguageDetector()
        with pytest.raises(DetectionError) as exc_info:
            detector.detect("This is just plain text")
        assert "Cannot detect language" in str(exc_info.value)

    def test_random_code_raises_detection_error(self):
        """Test that unrecognizable code raises DetectionError."""
        detector = LanguageDetector()
        with pytest.raises(DetectionError) as exc_info:
            detector.detect("foo = bar + baz")
        assert "Cannot detect language" in str(exc_info.value)

    def test_detection_error_includes_resolution(self):
        """Test that DetectionError includes resolution suggestions."""
        detector = LanguageDetector()
        with pytest.raises(DetectionError) as exc_info:
            detector.detect("invalid query")
        error_message = str(exc_info.value)
        assert "Resolution" in error_message or "Expected patterns" in error_message

    def test_detection_error_includes_input_preview(self):
        """Test that DetectionError includes input preview for debugging."""
        detector = LanguageDetector()
        long_input = "x" * 200
        with pytest.raises(DetectionError) as exc_info:
            detector.detect(long_input)
        error_message = str(exc_info.value)
        # Should include preview (truncated to 100 chars)
        assert "Input preview" in error_message or "xxx" in error_message


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_sql_with_dataframe_in_string_literal(self):
        """Test SQL query containing 'select' in string literal."""
        detector = LanguageDetector()
        query = "SELECT * FROM users WHERE description = 'select this'"
        assert detector.detect(query) == "sql"

    def test_scala_with_sql_keywords_in_filter(self):
        """Test Scala code with SQL keywords in filter condition."""
        detector = LanguageDetector()
        query = 'df.filter($"query_type" === "SELECT")'
        assert detector.detect(query) == "scala"

    def test_pyspark_with_sql_keywords_in_filter(self):
        """Test PySpark code with SQL keywords in filter condition."""
        detector = LanguageDetector()
        query = 'df.filter(col("query_type") == "SELECT")'
        assert detector.detect(query) == "pyspark"

    def test_multiline_sql_query(self):
        """Test detection of multiline SQL query."""
        detector = LanguageDetector()
        query = """
        SELECT 
            name,
            age,
            email
        FROM 
            users
        WHERE 
            age > 18
        """
        assert detector.detect(query) == "sql"

    def test_multiline_scala_query(self):
        """Test detection of multiline Scala query."""
        detector = LanguageDetector()
        query = """
        df
          .select($"name", $"age")
          .filter($"age" > 18)
        """
        assert detector.detect(query) == "scala"

    def test_multiline_pyspark_query(self):
        """Test detection of multiline PySpark query."""
        detector = LanguageDetector()
        query = """
        df
          .select(col("name"), col("age"))
          .filter(col("age") > 18)
        """
        assert detector.detect(query) == "pyspark"
