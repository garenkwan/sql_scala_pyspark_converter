"""
Custom exception classes for the SQL/Scala/PySpark converter module.

All exceptions inherit from ConverterError base class and provide
descriptive error messages with resolution suggestions.
"""


class ConverterError(Exception):
    """
    Base exception for all converter-related errors.
    
    This is the parent class for all custom exceptions in the converter module.
    Catch this exception to handle any converter-related error in a generic way.
    All specific exceptions (DetectionError, ParseError, etc.) inherit from this class.
    
    Attributes:
        message (str): Descriptive error message explaining what went wrong.
    
    Examples:
        Catch all converter errors:
        
        >>> from sql_scala_pyspark_converter import to_sql, ConverterError
        >>> try:
        ...     result = to_sql(user_query)
        >>> except ConverterError as e:
        ...     print(f"Conversion failed: {e}")
        ...     # Handle error gracefully
        
        Catch specific errors with fallback:
        
        >>> from sql_scala_pyspark_converter import (
        ...     to_pyspark, MappingError, ParseError, ConverterError
        ... )
        >>> try:
        ...     result = to_pyspark(query)
        >>> except MappingError as e:
        ...     print(f"Missing table mapping: {e}")
        >>> except ParseError as e:
        ...     print(f"Invalid syntax: {e}")
        >>> except ConverterError as e:
        ...     print(f"Other conversion error: {e}")
    
    Note:
        When catching exceptions, catch specific exception types first (like MappingError)
        before catching the base ConverterError to handle different error types appropriately.
    """
    pass


class DetectionError(ConverterError):
    """
    Raised when the input language cannot be automatically detected.
    
    This occurs when the input query doesn't match recognizable patterns for SQL, Scala Spark,
    or PySpark. The detector looks for specific syntax patterns like SQL keywords (SELECT, FROM),
    Scala column syntax ($"column"), or PySpark column syntax (col("column")).
    
    Common Causes:
        - Query is incomplete or truncated
        - Query uses unsupported or non-standard syntax
        - Query is empty or contains only whitespace
        - Query mixes multiple language syntaxes in an ambiguous way
        - Query contains only comments without actual code
    
    Resolution:
        - Ensure your query uses valid SQL, Scala Spark, or PySpark syntax
        - Check that the query is complete and not truncated
        - Verify that DataFrame method chains are properly formatted
        - Remove any non-standard syntax or comments that might confuse detection
        - For SQL, ensure it starts with SELECT, WITH, or other SQL keywords
        - For Scala, ensure it uses DataFrame methods with $"column" syntax
        - For PySpark, ensure it uses DataFrame methods with col("column") syntax
    
    Examples:
        Handle detection errors:
        
        >>> from sql_scala_pyspark_converter import to_sql, DetectionError
        >>> try:
        ...     result = to_sql("invalid query")
        >>> except DetectionError as e:
        ...     print(f"Could not detect language: {e}")
        ...     print("Please provide a valid SQL, Scala, or PySpark query")
        
        Validate before conversion:
        
        >>> from sql_scala_pyspark_converter import detect_language, DetectionError
        >>> query = get_user_input()
        >>> try:
        ...     lang = detect_language(query)
        ...     print(f"Detected {lang} query")
        >>> except DetectionError:
        ...     print("Unable to detect query language. Please check syntax.")
    """
    pass


class ParseError(ConverterError):
    """
    Raised when the input query cannot be parsed.
    
    This occurs when the query has invalid syntax for the detected language. The parser
    successfully identified the language but encountered syntax errors while trying to
    extract query components like columns, tables, conditions, or joins.
    
    Common Causes:
        - Missing or mismatched parentheses, quotes, or brackets
        - Misspelled SQL keywords (SELCT instead of SELECT)
        - Invalid method chain syntax in Scala or PySpark
        - Incomplete expressions or statements
        - Invalid column references or table names
        - Malformed JOIN conditions or WHERE clauses
        - Syntax that's valid in one language but detected as another
    
    Resolution:
        - Verify the query syntax is valid for the source language
        - Check for missing or mismatched parentheses, quotes, or brackets
        - Ensure all keywords are spelled correctly (SELECT, FROM, WHERE, etc.)
        - Validate that method chains are properly formatted with correct method names
        - For SQL: Use a SQL validator or linter to check syntax
        - For Scala: Ensure column references use $"column" syntax
        - For PySpark: Ensure column references use col("column") syntax
        - Check that all expressions are complete and properly terminated
    
    Examples:
        Handle parse errors:
        
        >>> from sql_scala_pyspark_converter import to_scala, ParseError
        >>> try:
        ...     result = to_scala("SELECT * FROM")  # Incomplete SQL
        >>> except ParseError as e:
        ...     print(f"Syntax error: {e}")
        ...     print("Please check your query syntax")
        
        Provide user feedback:
        
        >>> from sql_scala_pyspark_converter import to_pyspark, ParseError
        >>> query = get_user_input()
        >>> try:
        ...     result = to_pyspark(query)
        >>> except ParseError as e:
        ...     print(f"Invalid query syntax: {e}")
        ...     print("Common issues:")
        ...     print("- Check for missing parentheses or quotes")
        ...     print("- Verify all keywords are spelled correctly")
        ...     print("- Ensure the query is complete")
    """
    pass


class MappingError(ConverterError):
    """
    Raised when a required table mapping is missing from the configuration.
    
    This occurs when converting between languages and a table name or DataFrame reference
    doesn't have a corresponding mapping in the YAML configuration file. The converter needs
    these mappings to translate between SQL table names and Scala/PySpark DataFrame variable names.
    
    Common Causes:
        - Table name exists in query but not in table_mappings.yaml
        - DataFrame variable name not mapped in configuration
        - Typo in table name (mappings are case-sensitive)
        - YAML file doesn't contain the 'mappings' section
        - Empty or incomplete mappings configuration
    
    Resolution:
        - Add the missing table mapping to your table_mappings.yaml file
        - Ensure the mapping follows the format: sql_table_name: "dataframe_reference"
        - Verify the YAML file is in the correct location (default: current directory)
        - Check that table names match exactly (case-sensitive)
        - Ensure DataFrame variable names are quoted strings in YAML
        - Verify the mappings section exists and is properly formatted
    
    YAML Structure:
        version: "1.0"
        mappings:
          customers: "customerDF"
          orders: "orderDF"
          products: "productDF"
    
    Examples:
        Handle missing mappings:
        
        >>> from sql_scala_pyspark_converter import to_scala, MappingError
        >>> try:
        ...     result = to_scala("SELECT * FROM customers")
        >>> except MappingError as e:
        ...     print(f"Missing table mapping: {e}")
        ...     print("Add the following to table_mappings.yaml:")
        ...     print("  customers: 'customerDF'")
        
        Provide helpful error message:
        
        >>> from sql_scala_pyspark_converter import to_pyspark, MappingError
        >>> try:
        ...     result = to_pyspark(sql_query)
        >>> except MappingError as e:
        ...     print(f"Configuration error: {e}")
        ...     print("Please update your table_mappings.yaml file")
        ...     print("See documentation for mapping format")
        
        Use custom mapping file:
        
        >>> try:
        ...     result = to_scala(query, mapping_file="config/prod_mappings.yaml")
        >>> except MappingError as e:
        ...     print(f"Missing mapping in prod_mappings.yaml: {e}")
    
    Note:
        The error message typically includes the specific table name that's missing,
        making it easy to identify which mapping needs to be added to the configuration.
    """
    pass


class UnsupportedOperationError(ConverterError):
    """
    Raised when an operation cannot be converted to the target language.
    
    This occurs when the source query uses features that don't have direct equivalents
    in the target language or are not yet supported by the converter. Some advanced
    operations may be language-specific or require manual conversion.
    
    Common Causes:
        - Window functions (OVER, PARTITION BY, ROW_NUMBER, etc.)
        - User-defined functions (UDFs) that are language-specific
        - Complex subqueries beyond simple CTEs (Common Table Expressions)
        - Set operations (UNION, INTERSECT, EXCEPT)
        - Advanced aggregations not supported in target language
        - Language-specific functions without equivalents
        - Complex nested operations
        - Pivot/unpivot operations
    
    Resolution:
        - Check the documentation for supported operations
        - Consider simplifying the query to use only supported operations
        - Break complex queries into multiple simpler conversions
        - For complex operations, you may need to perform the conversion manually
        - Check if a future version of the converter supports this operation
        - Use alternative approaches that achieve the same result
    
    Supported Operations (v1.0):
        ✓ SELECT with column lists
        ✓ WHERE clauses with AND/OR conditions
        ✓ INNER, LEFT, RIGHT, FULL joins
        ✓ GROUP BY with basic aggregations (COUNT, SUM, AVG, MIN, MAX)
        ✓ ORDER BY with ASC/DESC
        ✓ Column aliases
        ✓ Table aliases
        ✓ Basic expressions and comparisons
    
    Unsupported Operations (v1.0):
        ✗ Window functions
        ✗ User-defined functions (UDFs)
        ✗ Complex subqueries
        ✗ UNION/INTERSECT/EXCEPT
        ✗ Pivot/unpivot
        ✗ Recursive CTEs
    
    Examples:
        Handle unsupported operations:
        
        >>> from sql_scala_pyspark_converter import to_pyspark, UnsupportedOperationError
        >>> try:
        ...     # Query with window function
        ...     result = to_pyspark("SELECT *, ROW_NUMBER() OVER (PARTITION BY id) FROM t")
        >>> except UnsupportedOperationError as e:
        ...     print(f"Operation not supported: {e}")
        ...     print("Window functions require manual conversion")
        
        Provide alternative suggestions:
        
        >>> from sql_scala_pyspark_converter import to_scala, UnsupportedOperationError
        >>> try:
        ...     result = to_scala(complex_query)
        >>> except UnsupportedOperationError as e:
        ...     print(f"Cannot convert: {e}")
        ...     print("Try simplifying the query or converting in parts")
        ...     print("See documentation for supported operations")
        
        Check operation support before conversion:
        
        >>> # For complex queries, consider breaking them down
        >>> simple_query = "SELECT id, name FROM customers WHERE age > 18"
        >>> result = to_pyspark(simple_query)  # This will work
    
    Note:
        The converter focuses on common DataFrame operations that have clear equivalents
        across SQL, Scala Spark, and PySpark. Advanced features may be added in future versions.
    """
    pass


class ConfigurationError(ConverterError):
    """
    Raised when the YAML configuration file is invalid or malformed.
    
    This occurs when the table_mappings.yaml file has structural issues, missing required
    fields, invalid YAML syntax, or cannot be loaded. The configuration file must follow
    a specific structure for the converter to read table mappings correctly.
    
    Common Causes:
        - YAML file not found at specified path
        - Invalid YAML syntax (indentation errors, missing colons, etc.)
        - Missing required fields ('version' or 'mappings')
        - Mappings section is not a dictionary
        - Values are not properly quoted strings
        - File contains tabs instead of spaces for indentation
        - File is empty or contains only comments
        - File permissions prevent reading
        - Malformed Unicode characters
    
    Resolution:
        - Verify the YAML file exists at the specified path
        - Ensure the YAML file has valid syntax (proper indentation, no tabs)
        - Check that the file contains required fields: 'version' and 'mappings'
        - Verify the mappings section is a dictionary (key-value pairs)
        - Ensure all values are properly quoted strings
        - Use spaces (not tabs) for indentation
        - Validate YAML syntax using an online YAML validator
        - Check file permissions allow reading
        - Ensure the file is saved with UTF-8 encoding
    
    Expected Structure:
        version: "1.0"
        mappings:
          sql_table_name: "dataframe_reference"
          customers: "customerDF"
          orders: "orderDF"
    
    Examples:
        Handle configuration errors:
        
        >>> from sql_scala_pyspark_converter import to_scala, ConfigurationError
        >>> try:
        ...     result = to_scala(query, mapping_file="config/mappings.yaml")
        >>> except ConfigurationError as e:
        ...     print(f"Configuration error: {e}")
        ...     print("Please check your YAML file structure")
        
        Validate configuration file:
        
        >>> from sql_scala_pyspark_converter import to_pyspark, ConfigurationError
        >>> try:
        ...     result = to_pyspark(query)
        >>> except ConfigurationError as e:
        ...     print(f"Invalid table_mappings.yaml: {e}")
        ...     print("Expected structure:")
        ...     print("  version: '1.0'")
        ...     print("  mappings:")
        ...     print("    table_name: 'dataframe_var'")
        
        Provide fallback for missing file:
        
        >>> from sql_scala_pyspark_converter import to_sql, ConfigurationError
        >>> try:
        ...     result = to_sql(query, mapping_file="custom_mappings.yaml")
        >>> except ConfigurationError as e:
        ...     print(f"Could not load custom mappings: {e}")
        ...     print("Falling back to default mappings")
        ...     result = to_sql(query)  # Use default file
    
    Valid YAML Example:
        # table_mappings.yaml
        version: "1.0"
        mappings:
          # SQL table name -> DataFrame variable name
          customers: "customerDF"
          orders: "orderDF"
          products: "productDF"
          order_items: "orderItemDF"
    
    Invalid YAML Examples:
        # Missing version field
        mappings:
          customers: "customerDF"
        
        # Invalid indentation
        version: "1.0"
        mappings:
        customers: "customerDF"  # Should be indented
        
        # Using tabs instead of spaces
        version: "1.0"
        mappings:
        	customers: "customerDF"  # Tab character - invalid!
    
    Note:
        The error message typically includes details about what's wrong with the
        configuration file, making it easier to identify and fix the issue.
    """
    pass
