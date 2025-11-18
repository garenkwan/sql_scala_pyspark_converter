"""
Public API for SQL/Scala/PySpark query conversion.

This module provides the main conversion functions that users interact with:
- to_sql(): Convert any query to SQL format
- to_scala(): Convert any query to Scala Spark format
- to_pyspark(): Convert any query to PySpark format

Each function automatically detects the source language and performs the
appropriate conversion. If the input is already in the target language,
it is returned unchanged.
"""

from typing import Optional

from .detector import LanguageDetector
from .config import TableMappings
from .parsers.sql_parser import SQLParser
from .parsers.scala_parser import ScalaParser
from .parsers.pyspark_parser import PySparkParser
from .generators.sql_generator import SQLGenerator
from .generators.scala_generator import ScalaGenerator
from .generators.pyspark_generator import PySparkGenerator
from .exceptions import (
    ConverterError,
    DetectionError,
    ParseError,
    MappingError,
    UnsupportedOperationError,
    ConfigurationError
)


def to_sql(query: str, mapping_file: str = "table_mappings.yaml") -> str:
    """
    Convert query to SQL format.
    
    Automatically detects if input is SQL, Scala, or PySpark and converts it to SQL.
    If input is already SQL, returns the input unchanged. This function is useful for
    documenting Spark transformations in SQL format or migrating Spark code to SQL-based
    systems.
    
    Args:
        query (str): Input query string in SQL, Scala Spark, or PySpark format.
                    Can be a complete query with SELECT, WHERE, JOIN, GROUP BY, and ORDER BY clauses.
        mapping_file (str, optional): Path to YAML file containing table name mappings between
                                     SQL table names and DataFrame variable names.
                                     Defaults to "table_mappings.yaml" in the current directory.
    
    Returns:
        str: SQL query string with proper formatting and indentation.
    
    Raises:
        DetectionError: If the input language cannot be automatically detected.
                       This happens when the query doesn't match SQL, Scala, or PySpark patterns.
        ParseError: If the input query has invalid syntax for the detected language.
                   Check for missing parentheses, quotes, or malformed method chains.
        MappingError: If a required table mapping is missing from the YAML configuration file.
                     Add the missing mapping to resolve this error.
        ConfigurationError: If the mapping file is invalid, malformed, or cannot be loaded.
                           Verify the YAML file structure and syntax.
        UnsupportedOperationError: If the query contains operations that cannot be converted to SQL.
                                  Some advanced Spark operations may not have SQL equivalents.
    
    Examples:
        Convert Scala Spark to SQL:
        
        >>> scala_query = 'customerDF.select($"id", $"name").filter($"status" === "active")'
        >>> sql = to_sql(scala_query)
        >>> print(sql)
        SELECT id, name
        FROM customers
        WHERE status = 'active'
        
        Convert PySpark to SQL:
        
        >>> pyspark_query = 'customer_df.select(col("id"), col("name")).filter(col("age") > 18)'
        >>> sql = to_sql(pyspark_query)
        >>> print(sql)
        SELECT id, name
        FROM customers
        WHERE age > 18
        
        SQL input returns unchanged:
        
        >>> sql_query = "SELECT * FROM customers"
        >>> result = to_sql(sql_query)
        >>> print(result)
        SELECT * FROM customers
        
        Convert query with JOIN:
        
        >>> scala_query = '''customerDF.join(orderDF, $"customer_id" === $"id", "inner")
        ...                  .select($"name", $"order_total")'''
        >>> sql = to_sql(scala_query)
        >>> print(sql)
        SELECT name, order_total
        FROM customers
        INNER JOIN orders ON customer_id = id
        
        Using custom mapping file:
        
        >>> sql = to_sql(scala_query, mapping_file="config/my_mappings.yaml")
    
    Note:
        The function automatically detects the source language, so you don't need to
        specify it. Language detection is based on syntax patterns like DataFrame methods,
        column references ($"col" for Scala, col("col") for PySpark), and SQL keywords.
    """
    try:
        # Detect source language
        detector = LanguageDetector()
        source_lang = detector.detect(query)
        
        # If already SQL, return unchanged
        if source_lang == "sql":
            return query
        
        # Load table mappings
        mappings = TableMappings(mapping_file)
        
        # Parse the source query
        if source_lang == "scala":
            parser = ScalaParser()
        elif source_lang == "pyspark":
            parser = PySparkParser()
        else:
            raise DetectionError(f"Unsupported source language: {source_lang}")
        
        query_ir = parser.parse(query)
        
        # Generate SQL
        generator = SQLGenerator(mappings)
        sql_query = generator.generate(query_ir)
        
        return sql_query
        
    except (DetectionError, ParseError, MappingError, ConfigurationError, UnsupportedOperationError) as e:
        # Re-raise converter errors as-is
        raise
    except Exception as e:
        # Wrap unexpected errors
        raise ConverterError(f"Failed to convert query to SQL: {str(e)}")


def to_scala(query: str, mapping_file: str = "table_mappings.yaml") -> str:
    """
    Convert query to Scala Spark format.
    
    Automatically detects if input is SQL, Scala, or PySpark and converts it to Scala Spark
    DataFrame API code. If input is already Scala, returns the input unchanged. This function
    is useful for migrating SQL queries to Scala Spark applications or converting PySpark
    code to Scala.
    
    Args:
        query (str): Input query string in SQL, Scala Spark, or PySpark format.
                    Can include SELECT, WHERE, JOIN, GROUP BY, and ORDER BY operations.
        mapping_file (str, optional): Path to YAML file containing table name mappings between
                                     SQL table names and DataFrame variable names.
                                     Defaults to "table_mappings.yaml" in the current directory.
    
    Returns:
        str: Scala Spark DataFrame code string with method chaining and proper formatting.
             Uses Scala-specific syntax like $"column" for column references and === for equality.
    
    Raises:
        DetectionError: If the input language cannot be automatically detected.
                       This happens when the query doesn't match SQL, Scala, or PySpark patterns.
        ParseError: If the input query has invalid syntax for the detected language.
                   Check for missing parentheses, quotes, or malformed SQL statements.
        MappingError: If a required table mapping is missing from the YAML configuration file.
                     Add the missing mapping to resolve this error.
        ConfigurationError: If the mapping file is invalid, malformed, or cannot be loaded.
                           Verify the YAML file structure and syntax.
        UnsupportedOperationError: If the query contains operations that cannot be converted to Scala.
                                  Some SQL operations may not have direct Scala DataFrame equivalents.
    
    Examples:
        Convert SQL to Scala:
        
        >>> sql_query = "SELECT id, name FROM customers WHERE status = 'active'"
        >>> scala = to_scala(sql_query)
        >>> print(scala)
        customerDF.
          select($"id", $"name").
          filter($"status" === "active")
        
        Convert PySpark to Scala:
        
        >>> pyspark_query = 'customer_df.select(col("id")).filter(col("age") > 18)'
        >>> scala = to_scala(pyspark_query)
        >>> print(scala)
        customerDF.
          select($"id").
          filter($"age" > 18)
        
        Scala input returns unchanged:
        
        >>> scala_query = 'df.select($"id")'
        >>> result = to_scala(scala_query)
        >>> print(result)
        df.select($"id")
        
        Convert query with aggregation:
        
        >>> sql_query = "SELECT country, COUNT(*) as total FROM customers GROUP BY country"
        >>> scala = to_scala(sql_query)
        >>> print(scala)
        customerDF.
          groupBy($"country").
          agg(count("*").as("total"))
        
        Convert query with JOIN and ORDER BY:
        
        >>> sql_query = '''SELECT c.name, o.total 
        ...                FROM customers c 
        ...                INNER JOIN orders o ON c.id = o.customer_id 
        ...                ORDER BY o.total DESC'''
        >>> scala = to_scala(sql_query)
        >>> print(scala)
        customerDF.as("c").
          join(orderDF.as("o"), $"c.id" === $"o.customer_id", "inner").
          select($"c.name", $"o.total").
          orderBy($"o.total".desc)
        
        Using custom mapping file:
        
        >>> scala = to_scala(sql_query, mapping_file="config/my_mappings.yaml")
    
    Note:
        The generated Scala code uses the DataFrame API with method chaining.
        Column references use the $"column" syntax, and equality comparisons use ===.
        The code is formatted with proper indentation for readability.
    """
    try:
        # Detect source language
        detector = LanguageDetector()
        source_lang = detector.detect(query)
        
        # If already Scala, return unchanged
        if source_lang == "scala":
            return query
        
        # Load table mappings
        mappings = TableMappings(mapping_file)
        
        # Parse the source query
        if source_lang == "sql":
            parser = SQLParser()
        elif source_lang == "pyspark":
            parser = PySparkParser()
        else:
            raise DetectionError(f"Unsupported source language: {source_lang}")
        
        query_ir = parser.parse(query)
        
        # Generate Scala
        generator = ScalaGenerator(mappings)
        scala_query = generator.generate(query_ir)
        
        return scala_query
        
    except (DetectionError, ParseError, MappingError, ConfigurationError, UnsupportedOperationError) as e:
        # Re-raise converter errors as-is
        raise
    except Exception as e:
        # Wrap unexpected errors
        raise ConverterError(f"Failed to convert query to Scala: {str(e)}")


def to_pyspark(query: str, mapping_file: str = "table_mappings.yaml") -> str:
    """
    Convert query to PySpark format.
    
    Automatically detects if input is SQL, Scala, or PySpark and converts it to PySpark
    DataFrame API code. If input is already PySpark, returns the input unchanged. This function
    is useful for migrating SQL queries to PySpark applications or converting Scala Spark
    code to Python.
    
    Args:
        query (str): Input query string in SQL, Scala Spark, or PySpark format.
                    Can include SELECT, WHERE, JOIN, GROUP BY, and ORDER BY operations.
        mapping_file (str, optional): Path to YAML file containing table name mappings between
                                     SQL table names and DataFrame variable names.
                                     Defaults to "table_mappings.yaml" in the current directory.
    
    Returns:
        str: PySpark DataFrame code string with method chaining and proper formatting.
             Uses Python-specific syntax like col("column") for column references and == for equality.
    
    Raises:
        DetectionError: If the input language cannot be automatically detected.
                       This happens when the query doesn't match SQL, Scala, or PySpark patterns.
        ParseError: If the input query has invalid syntax for the detected language.
                   Check for missing parentheses, quotes, or malformed SQL statements.
        MappingError: If a required table mapping is missing from the YAML configuration file.
                     Add the missing mapping to resolve this error.
        ConfigurationError: If the mapping file is invalid, malformed, or cannot be loaded.
                           Verify the YAML file structure and syntax.
        UnsupportedOperationError: If the query contains operations that cannot be converted to PySpark.
                                  Some SQL operations may not have direct PySpark DataFrame equivalents.
    
    Examples:
        Convert SQL to PySpark:
        
        >>> sql_query = "SELECT id, name FROM customers WHERE status = 'active'"
        >>> pyspark = to_pyspark(sql_query)
        >>> print(pyspark)
        customer_df.\\
          select(col("id"), col("name")).\\
          filter(col("status") == "active")
        
        Convert Scala to PySpark:
        
        >>> scala_query = 'customerDF.select($"id").filter($"age" > 18)'
        >>> pyspark = to_pyspark(scala_query)
        >>> print(pyspark)
        customer_df.\\
          select(col("id")).\\
          filter(col("age") > 18)
        
        PySpark input returns unchanged:
        
        >>> pyspark_query = 'df.select(col("id"))'
        >>> result = to_pyspark(pyspark_query)
        >>> print(result)
        df.select(col("id"))
        
        Convert query with aggregation:
        
        >>> sql_query = "SELECT country, COUNT(*) as total FROM customers GROUP BY country"
        >>> pyspark = to_pyspark(sql_query)
        >>> print(pyspark)
        customer_df.\\
          groupBy(col("country")).\\
          agg(count("*").alias("total"))
        
        Convert query with JOIN and ORDER BY:
        
        >>> sql_query = '''SELECT c.name, o.total 
        ...                FROM customers c 
        ...                INNER JOIN orders o ON c.id = o.customer_id 
        ...                ORDER BY o.total DESC'''
        >>> pyspark = to_pyspark(sql_query)
        >>> print(pyspark)
        customer_df.alias("c").\\
          join(order_df.alias("o"), col("c.id") == col("o.customer_id"), "inner").\\
          select(col("c.name"), col("o.total")).\\
          orderBy(col("o.total").desc())
        
        Using custom mapping file:
        
        >>> pyspark = to_pyspark(sql_query, mapping_file="config/my_mappings.yaml")
        
        Use in Jupyter notebook:
        
        >>> from sql_scala_pyspark_converter import to_pyspark
        >>> sql = "SELECT * FROM customers WHERE age > 25"
        >>> pyspark_code = to_pyspark(sql)
        >>> print(pyspark_code)
        customer_df.\\
          select(col("*")).\\
          filter(col("age") > 25)
    
    Note:
        The generated PySpark code uses the DataFrame API with method chaining.
        Column references use the col("column") function, and equality comparisons use ==.
        The code is formatted with proper indentation and line continuations for readability.
        Remember to import necessary functions: from pyspark.sql.functions import col
    """
    try:
        # Detect source language
        detector = LanguageDetector()
        source_lang = detector.detect(query)
        
        # If already PySpark, return unchanged
        if source_lang == "pyspark":
            return query
        
        # Load table mappings
        mappings = TableMappings(mapping_file)
        
        # Parse the source query
        if source_lang == "sql":
            parser = SQLParser()
        elif source_lang == "scala":
            parser = ScalaParser()
        else:
            raise DetectionError(f"Unsupported source language: {source_lang}")
        
        query_ir = parser.parse(query)
        
        # Generate PySpark
        generator = PySparkGenerator(mappings)
        pyspark_query = generator.generate(query_ir)
        
        return pyspark_query
        
    except (DetectionError, ParseError, MappingError, ConfigurationError, UnsupportedOperationError) as e:
        # Re-raise converter errors as-is
        raise
    except Exception as e:
        # Wrap unexpected errors
        raise ConverterError(f"Failed to convert query to PySpark: {str(e)}")


def detect_language(query: str) -> str:
    """
    Detect the language of the input query.
    
    This is a utility function that exposes the language detection capability
    for users who want to check what language their query is in before conversion.
    Useful for validation, debugging, or conditional processing based on query type.
    
    The detection is based on syntax patterns:
    - SQL: Presence of SELECT, FROM, WHERE keywords and SQL-style syntax
    - Scala: DataFrame methods with Scala syntax ($"column", ===, DataFrame variable names)
    - PySpark: DataFrame methods with Python syntax (col("column"), ==, snake_case names)
    
    Args:
        query (str): Input query string in any supported format (SQL, Scala, or PySpark).
    
    Returns:
        str: Detected language as one of: "sql", "scala", or "pyspark"
    
    Raises:
        DetectionError: If the input language cannot be automatically detected.
                       This happens when the query doesn't match any known patterns
                       or is ambiguous between multiple languages.
    
    Examples:
        Detect SQL query:
        
        >>> detect_language("SELECT * FROM customers")
        'sql'
        >>> detect_language("SELECT id, name FROM users WHERE age > 18")
        'sql'
        
        Detect Scala Spark code:
        
        >>> detect_language('df.select($"id")')
        'scala'
        >>> detect_language('customerDF.filter($"status" === "active")')
        'scala'
        
        Detect PySpark code:
        
        >>> detect_language('df.select(col("id"))')
        'pyspark'
        >>> detect_language('customer_df.filter(col("status") == "active")')
        'pyspark'
        
        Use for conditional processing:
        
        >>> query = get_user_input()
        >>> lang = detect_language(query)
        >>> if lang == "sql":
        ...     result = to_pyspark(query)
        >>> elif lang == "scala":
        ...     result = to_sql(query)
        >>> else:
        ...     result = query
        
        Handle detection errors:
        
        >>> try:
        ...     lang = detect_language("invalid query syntax")
        >>> except DetectionError as e:
        ...     print(f"Could not detect language: {e}")
    
    Note:
        Detection is performed automatically by to_sql(), to_scala(), and to_pyspark()
        functions, so you typically don't need to call this function explicitly unless
        you need to know the language before conversion.
    """
    detector = LanguageDetector()
    return detector.detect(query)
