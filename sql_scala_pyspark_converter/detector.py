"""
Language detection module for SQL, Scala Spark, and PySpark queries.

This module provides automatic language detection to identify whether
input code is SQL, Scala Spark, or PySpark format.
"""

import re
from .exceptions import DetectionError


class LanguageDetector:
    """
    Detects whether input is SQL, Scala Spark, or PySpark code.
    
    Uses pattern matching to identify language-specific syntax and keywords.
    """
    
    def detect(self, query: str) -> str:
        """
        Analyze query and return detected language.
        
        Args:
            query: The input query string to analyze
            
        Returns:
            str: One of "sql", "scala", or "pyspark"
            
        Raises:
            DetectionError: If language cannot be determined
            
        Example:
            >>> detector = LanguageDetector()
            >>> detector.detect("SELECT * FROM customers")
            'sql'
            >>> detector.detect('df.select($"name", $"age")')
            'scala'
            >>> detector.detect('df.select(col("name"), col("age"))')
            'pyspark'
        """
        if not query or not query.strip():
            raise DetectionError(
                "Cannot detect language: input query is empty.\n\n"
                "Resolution: Provide a valid SQL, Scala Spark, or PySpark query."
            )
        
        query = query.strip()
        
        # Check each language pattern
        is_sql = self._is_sql(query)
        is_scala = self._is_scala(query)
        is_pyspark = self._is_pyspark(query)
        
        # Determine language based on pattern matches
        if is_sql and not is_scala and not is_pyspark:
            return "sql"
        elif is_scala and not is_sql:
            return "scala"
        elif is_pyspark and not is_sql:
            return "pyspark"
        elif is_sql and (is_scala or is_pyspark):
            # SQL keywords might appear in Scala/PySpark strings, prefer DataFrame syntax
            if is_scala:
                return "scala"
            elif is_pyspark:
                return "pyspark"
        
        # Could not determine language
        raise DetectionError(
            f"Cannot detect language: input does not match SQL, Scala, or PySpark patterns.\n\n"
            f"Input preview: {query[:100]}...\n\n"
            "Resolution:\n"
            "- Ensure your query uses valid SQL, Scala Spark, or PySpark syntax\n"
            "- Check that the query is complete and not truncated\n"
            "- Verify that DataFrame method chains are properly formatted\n\n"
            "Expected patterns:\n"
            "- SQL: SELECT ... FROM ...\n"
            "- Scala: df.select($\"column\") or df.filter($\"col\" === value)\n"
            "- PySpark: df.select(col(\"column\")) or df.filter(col(\"col\") == value)"
        )
    
    def _is_sql(self, query: str) -> bool:
        """
        Check if query matches SQL patterns.
        
        Args:
            query: The input query string
            
        Returns:
            bool: True if query appears to be SQL
        """
        query_upper = query.upper()
        
        # SQL queries typically start with SELECT, WITH, INSERT, UPDATE, DELETE
        sql_start_keywords = ['SELECT', 'WITH', 'INSERT', 'UPDATE', 'DELETE']
        starts_with_sql = any(query_upper.strip().startswith(kw) for kw in sql_start_keywords)
        
        # SQL queries contain FROM keyword
        has_from = re.search(r'\bFROM\b', query_upper) is not None
        
        # SQL uses standard comparison operators and keywords
        has_sql_keywords = any(
            re.search(rf'\b{kw}\b', query_upper) 
            for kw in ['WHERE', 'JOIN', 'GROUP BY', 'ORDER BY', 'HAVING', 'LIMIT']
        )
        
        # SQL doesn't have DataFrame method chains
        has_dataframe_methods = bool(re.search(r'\.\s*(select|filter|join|groupBy|orderBy)\s*\(', query))
        
        # Consider it SQL if it starts with SQL keywords and has FROM, or has SQL keywords without DataFrame methods
        return (starts_with_sql and has_from) or (has_sql_keywords and not has_dataframe_methods)
    
    def _is_scala(self, query: str) -> bool:
        """
        Check if query matches Scala Spark patterns.
        
        Args:
            query: The input query string
            
        Returns:
            bool: True if query appears to be Scala Spark
        """
        # Scala uses DataFrame method chains
        has_dataframe_methods = bool(re.search(r'\.\s*(select|filter|join|groupBy|orderBy|agg|where)\s*\(', query))
        
        # Scala uses $"column" syntax for column references
        has_scala_column_syntax = bool(re.search(r'\$"[^"]+"|`[^`]+`', query))
        
        # Scala uses === for equality comparison
        has_scala_equality = '===' in query
        
        # Scala uses && and || for logical operators
        has_scala_logical = bool(re.search(r'&&|\|\|', query))
        
        # Scala might use .as() for aliasing
        has_scala_alias = bool(re.search(r'\.as\s*\(', query))
        
        # Strong indicators: DataFrame methods + Scala-specific syntax
        if has_dataframe_methods and (has_scala_column_syntax or has_scala_equality):
            return True
        
        # Weaker indicator: DataFrame methods + Scala logical operators
        if has_dataframe_methods and has_scala_logical:
            return True
        
        # DataFrame methods with Scala aliasing
        if has_dataframe_methods and has_scala_alias:
            return True
        
        return False
    
    def _is_pyspark(self, query: str) -> bool:
        """
        Check if query matches PySpark patterns.
        
        Args:
            query: The input query string
            
        Returns:
            bool: True if query appears to be PySpark
        """
        # PySpark uses DataFrame method chains
        has_dataframe_methods = bool(re.search(r'\.\s*(select|filter|join|groupBy|orderBy|agg|where)\s*\(', query))
        
        # PySpark uses col() function for column references
        has_pyspark_col = bool(re.search(r'\bcol\s*\(', query))
        
        # PySpark uses F. prefix for functions (from pyspark.sql import functions as F)
        has_pyspark_functions = bool(re.search(r'\bF\.[a-z_]+\s*\(', query))
        
        # PySpark uses == for equality (not ===)
        has_python_equality = bool(re.search(r'==(?!=)', query))
        
        # PySpark uses & and | for logical operators (not && and ||)
        has_python_logical = bool(re.search(r'(?<![&|])[&|](?![&|])', query))
        
        # PySpark uses .alias() for column aliasing
        has_python_alias = bool(re.search(r'\.alias\s*\(', query))
        
        # Strong indicators: DataFrame methods + PySpark-specific syntax
        if has_dataframe_methods and has_pyspark_col:
            return True
        
        if has_dataframe_methods and has_pyspark_functions:
            return True
        
        # Weaker indicators: DataFrame methods + Python operators
        if has_dataframe_methods and (has_python_equality or has_python_logical):
            return True
        
        # DataFrame methods with Python aliasing
        if has_dataframe_methods and has_python_alias:
            return True
        
        return False
