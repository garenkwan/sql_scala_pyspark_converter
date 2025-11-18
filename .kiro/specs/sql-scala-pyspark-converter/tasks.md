# Implementation Plan

- [x] 1. Set up project structure and dependencies
  - Create package directory structure with all required modules
  - Create setup.py or pyproject.toml with Python 3.12.8 requirement
  - Add dependencies: pyyaml, sqlparse, pytest, pytest-cov
  - Create placeholder YAML file for table mappings
  - Create new venv in ~/venv/sql_scala_pyspark_converter and use this env for all subsequent tasks
  - _Requirements: 7.1, 10.1, 10.4, 8.2_

- [x] 2. Implement exception classes
  - Create exceptions.py with all custom exception classes
  - Implement ConverterError base class
  - Implement DetectionError, ParseError, MappingError, UnsupportedOperationError, ConfigurationError
  - Add descriptive error messages with resolution suggestions
  - _Requirements: 8.4, 11.4_

- [x] 3. Implement intermediate representation models
  - Create models.py with dataclass definitions
  - Implement Column, Table, JoinClause, QueryIR classes
  - Add type hints for all fields
  - _Requirements: 1.4, 2.3, 3.3, 4.3, 5.3, 6.3_

- [x] 4. Implement configuration manager
  - Create config.py with TableMappings class
  - Implement YAML file loading with pyyaml
  - Implement get_scala_table() and get_sql_table() methods
  - Implement validation logic for YAML structure
  - Raise ConfigurationError for invalid YAML
  - Raise MappingError for missing table mappings
  - _Requirements: 8.1, 8.3, 8.4, 1.3_

- [x] 5. Implement language detector
  - Create detector.py with LanguageDetector class
  - Implement detect() method that returns "sql", "scala", or "pyspark"
  - Implement _is_sql() with SQL pattern matching (SELECT, FROM keywords)
  - Implement _is_scala() with Scala pattern matching (DataFrame methods, $"column", ===)
  - Implement _is_pyspark() with PySpark pattern matching (DataFrame methods, col(), ==)
  - Raise DetectionError if language cannot be determined
  - _Requirements: 12.1, 12.3_

- [x] 6. Implement SQL parser
  - Create parsers/sql_parser.py with SQLParser class
  - Use sqlparse library to tokenize SQL queries
  - Extract SELECT columns and convert to Column objects
  - Extract FROM tables and convert to Table objects
  - Extract WHERE conditions
  - Extract JOIN clauses and convert to JoinClause objects
  - Extract GROUP BY columns
  - Extract ORDER BY columns with direction
  - Return QueryIR object
  - Raise ParseError for invalid SQL syntax
  - _Requirements: 1.1, 1.2, 1.4, 2.1, 2.2, 2.3_

- [x] 7. Implement Scala parser
  - Create parsers/scala_parser.py with ScalaParser class
  - Parse Scala DataFrame method chains (.select, .filter, .join, .groupBy, .orderBy)
  - Extract column expressions from Scala syntax ($"column")
  - Extract filter conditions
  - Extract join operations and conditions
  - Extract groupBy and orderBy operations
  - Return QueryIR object
  - Raise ParseError for invalid Scala syntax
  - Raise UnsupportedOperationError for operations that cannot be converted
  - **NOTE**: Skip testing using api.py during implementation - api.py is not yet complete. Testing will be done in task 13.
  - _Requirements: 3.1, 3.3, 3.4, 4.1, 4.2, 4.3, 4.4_

- [x] 8. Implement PySpark parser
  - Create parsers/pyspark_parser.py with PySparkParser class
  - Parse PySpark DataFrame method chains (.select, .filter, .join, .groupBy, .orderBy)
  - Extract column expressions from PySpark syntax (col("column"))
  - Extract filter conditions
  - Extract join operations and conditions
  - Extract groupBy and orderBy operations
  - Return QueryIR object
  - Raise ParseError for invalid PySpark syntax
  - Raise UnsupportedOperationError for operations that cannot be converted
  - **NOTE**: Skip testing using api.py during implementation - api.py is not yet complete. Testing will be done in task 13.
  - _Requirements: 5.1, 5.3, 5.4, 6.1, 6.2, 6.3, 6.4_

- [x] 9. Implement SQL generator
  - Create generators/sql_generator.py with SQLGenerator class
  - Generate SELECT clause from Column objects
  - Generate FROM clause from Table objects using reverse table mappings
  - Generate WHERE clause from conditions
  - Generate JOIN clauses from JoinClause objects
  - Generate GROUP BY clause
  - Generate ORDER BY clause with ASC/DESC
  - Format output for readability
  - **NOTE**: Skip testing using api.py during implementation - api.py is not yet complete. Testing will be done in task 13.
  - _Requirements: 3.1, 3.2, 3.3, 5.1, 5.2, 5.3_

- [x] 10. Implement Scala generator
  - Create generators/scala_generator.py with ScalaGenerator class
  - Generate DataFrame variable references using table mappings
  - Generate .select() method with Scala column syntax ($"column")
  - Generate .filter() method with Scala conditions (===, &&, ||)
  - Generate .join() method with join types and conditions
  - Generate .groupBy() and aggregation methods
  - Generate .orderBy() method with asc/desc
  - Format output as Scala method chain
  - **NOTE**: Skip testing using api.py during implementation - api.py is not yet complete. Testing will be done in task 13.
  - _Requirements: 1.1, 1.2, 1.4, 4.1, 4.2, 4.3, 4.4, 6.1, 6.2, 6.3, 6.4_

- [x] 11. Implement PySpark generator
  - Create generators/pyspark_generator.py with PySparkGenerator class
  - Generate DataFrame variable references using table mappings
  - Generate .select() method with PySpark column syntax (col("column"))
  - Generate .filter() method with PySpark conditions (==, &, |)
  - Generate .join() method with join types and conditions
  - Generate .groupBy() and aggregation methods
  - Generate .orderBy() method with asc/desc
  - Format output as PySpark method chain
  - **NOTE**: Skip testing using api.py during implementation - api.py is not yet complete. Testing will be done in task 13.
  - _Requirements: 2.1, 2.2, 2.3, 2.4, 4.1, 4.2, 4.3, 4.4, 5.1, 5.2, 5.3_

- [x] 12. Implement public API functions
  - Create api.py with to_sql(), to_scala(), to_pyspark() functions
  - Each function accepts query string and optional mapping_file parameter
  - Use LanguageDetector to detect source language
  - Return input unchanged if source matches target language
  - Route to appropriate parser based on detected language
  - Route to appropriate generator based on target language
  - Pass table mappings to parsers and generators
  - Handle all exceptions and provide clear error messages
  - **NOTE**: Skip testing using api.py during implementation - this IS the api.py task. Testing will be done in task 13.
  - _Requirements: 7.2, 7.3, 12.1, 12.2, 12.3, 12.4_

- [x] 13. Test all components that were skipped during implementation
  - Test language detector (task 5) using api.py for end-to-end validation
  - Test SQL parser (task 6) using api.py for integration validation
  - Test Scala parser (task 7) using api.py for integration validation
  - Test PySpark parser (task 8) using api.py for integration validation
  - Test SQL generator (task 9) using api.py for integration validation
  - Test Scala generator (task 10) using api.py for integration validation
  - Test PySpark generator (task 11) using api.py for integration validation
  - Verify all parsers and generators work correctly through the public API
  - Test error handling and exception propagation through the API
  - _Requirements: 7.2, 7.3, 9.1, 9.2, 9.3, 12.1, 12.2, 12.3, 12.4_

- [x] 14. Create package exports
  - Update __init__.py to export to_sql, to_scala, to_pyspark functions
  - Export custom exception classes for user error handling
  - Add package metadata (__version__, __author__)
  - _Requirements: 7.1, 7.2_

- [x] 15. Create placeholder YAML file
  - Create table_mappings.yaml in project root
  - Add version field and mappings structure
  - Include example mappings with comments
  - Add instructions for users to customize
  - _Requirements: 8.2_

- [x] 16. Write tests for exception classes
  - Create tests/test_exceptions.py
  - Test that all exception classes can be instantiated
  - Test exception inheritance hierarchy
  - _Requirements: 9.1, 9.3_

- [x] 17. Write tests for configuration manager
  - Create tests/test_config.py
  - Test loading valid YAML file
  - Test validation of YAML structure
  - Test get_scala_table() with valid and missing mappings
  - Test get_sql_table() with reverse lookups
  - Test ConfigurationError for malformed YAML
  - Test MappingError for missing table mappings
  - _Requirements: 8.1, 8.3, 8.4, 9.1, 9.3_

- [x] 18. Write tests for language detector
  - Create tests/test_detector.py
  - Test detection of SQL queries (various SELECT patterns)
  - Test detection of Scala code (DataFrame methods, Scala syntax)
  - Test detection of PySpark code (DataFrame methods, Python syntax)
  - Test DetectionError for ambiguous input
  - _Requirements: 9.1, 9.3_

- [x] 19. Write tests for SQL parser
  - Create tests/test_sql_parser.py
  - Test parsing simple SELECT queries
  - Test parsing queries with WHERE clauses
  - Test parsing queries with JOINs
  - Test parsing queries with GROUP BY
  - Test parsing queries with ORDER BY
  - Test ParseError for invalid SQL
  - _Requirements: 9.1, 9.2, 9.3_

- [x] 20. Write tests for Scala parser
  - Create tests/test_scala_parser.py
  - Test parsing .select() operations
  - Test parsing .filter() operations
  - Test parsing .join() operations
  - Test parsing .groupBy() operations
  - Test parsing .orderBy() operations
  - Test ParseError for invalid Scala
  - Test UnsupportedOperationError for unsupported operations
  - _Requirements: 9.1, 9.2, 9.3_

- [x] 21. Write tests for PySpark parser
  - Create tests/test_pyspark_parser.py
  - Test parsing .select() operations
  - Test parsing .filter() operations
  - Test parsing .join() operations
  - Test parsing .groupBy() operations
  - Test parsing .orderBy() operations
  - Test ParseError for invalid PySpark
  - Test UnsupportedOperationError for unsupported operations
  - _Requirements: 9.1, 9.2, 9.3_

- [x] 22. Write tests for SQL generator
  - Create tests/test_sql_generator.py
  - Test generating SELECT statements
  - Test generating WHERE clauses
  - Test generating JOIN clauses
  - Test generating GROUP BY clauses
  - Test generating ORDER BY clauses
  - Test table name mapping from Scala/PySpark to SQL
  - _Requirements: 9.1, 9.2_

- [x] 23. Write tests for Scala generator
  - Create tests/test_scala_generator.py
  - Test generating .select() methods
  - Test generating .filter() methods with Scala syntax
  - Test generating .join() methods
  - Test generating .groupBy() methods
  - Test generating .orderBy() methods
  - Test table name mapping from SQL to Scala
  - _Requirements: 9.1, 9.2_

- [x] 24. Write tests for PySpark generator
  - Create tests/test_pyspark_generator.py
  - Test generating .select() methods
  - Test generating .filter() methods with PySpark syntax
  - Test generating .join() methods
  - Test generating .groupBy() methods
  - Test generating .orderBy() methods
  - Test table name mapping from SQL to PySpark
  - _Requirements: 9.1, 9.2_

- [x] 25. Write integration tests for API functions
  - Create tests/test_api.py
  - Test to_sql() with SQL input (passthrough)
  - Test to_sql() with Scala input (conversion)
  - Test to_sql() with PySpark input (conversion)
  - Test to_scala() with SQL input (conversion)
  - Test to_scala() with Scala input (passthrough)
  - Test to_scala() with PySpark input (conversion)
  - Test to_pyspark() with SQL input (conversion)
  - Test to_pyspark() with Scala input (conversion)
  - Test to_pyspark() with PySpark input (passthrough)
  - Test error handling for all functions
  - _Requirements: 7.2, 9.1, 9.2, 9.3, 12.4_

- [x] 26. Write end-to-end integration tests
  - Create tests/test_integration.py
  - Test complete conversion workflows with complex queries
  - Test queries with multiple JOINs
  - Test queries with GROUP BY and aggregations
  - Test queries with ORDER BY
  - Test error propagation through full stack
  - _Requirements: 9.1, 9.2_

- [x] 27. Verify 90% test coverage
  - Run pytest with coverage reporting
  - Ensure most lines in all modules are covered
  - Add additional tests for any uncovered code paths
  - Generate HTML coverage report
  - _Requirements: 9.1, 9.4_

- [x] 28. Write comprehensive README
  - Create README.md with installation instructions
  - Add quick start examples showing to_sql(), to_scala(), to_pyspark()
  - Explain automatic language detection feature
  - Document YAML configuration file structure
  - Add supported operations matrix
  - Include troubleshooting section with common errors
  - Add examples for all three conversion functions
  - _Requirements: 11.1_

- [x] 29. Add docstrings to all public functions
  - Add comprehensive docstrings to to_sql(), to_scala(), to_pyspark()
  - Include parameter descriptions with types
  - Include return value descriptions
  - Add usage examples in docstrings
  - Document exceptions that can be raised
  - Add docstrings to exception classes
  - _Requirements: 11.2_

- [x] 30. Create example Jupyter notebook
  - Create examples/conversion_examples.ipynb
  - Show installation and import
  - Demonstrate to_sql() with various inputs
  - Demonstrate to_scala() with various inputs
  - Demonstrate to_pyspark() with various inputs
  - Show how to configure table mappings
  - Include error handling examples
  - Add real-world use case scenarios
  - _Requirements: 11.3_

- [x] 31. Final validation and packaging
  - Test installation in clean Python 3.12.8 environment
  - Verify all imports work correctly
  - Run full test suite and confirm 100% coverage
  - Verify README examples work as documented
  - Test example notebook executes without errors
  - Create distribution package (wheel/sdist)
  - _Requirements: 7.1, 10.1, 10.3_

- [x] 32. Verify test suite and coverage completion
  - Run pytest with coverage report: `pytest --cov=sql_scala_pyspark_converter --cov-report=term-missing`
  - Confirm 100% code coverage is achieved
  - Verify all test cases pass without errors
  - Check coverage report for any missing lines or branches
  - Ensure no tests are skipped or marked as xfail
  - Validate that all edge cases are covered
  - _Requirements: 11.1, 11.2, 11.3_
