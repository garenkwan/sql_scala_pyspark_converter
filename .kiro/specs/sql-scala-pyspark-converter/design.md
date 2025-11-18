# Design Document

## Overview

The SQL/Scala/PySpark Converter is a Python module that enables conversions between SQL, Scala Spark, and PySpark query formats. The module is designed for data analysts working in Jupyter notebooks who need to translate queries between different Spark execution environments.

The converter provides three simple functions (`to_sql()`, `to_scala()`, `to_pyspark()`) that automatically detect the source language and perform the appropriate conversion. If the input is already in the target language, it is returned unchanged. The converter uses a parser-transformer-generator architecture where each language has dedicated parsers and generators, with a common intermediate representation (IR) for transformations. Table name mappings are externalized in a YAML configuration file to allow flexible customization without code changes.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    User[Data Analyst in Jupyter] --> API[to_sql / to_scala / to_pyspark]
    API --> Detector[Language Detector]
    API --> Config[Configuration Manager]
    
    Config --> YAML[YAML Table Mappings]
    
    Detector --> Check{Same Language?}
    Check -->|Yes| Return[Return Input Unchanged]
    Check -->|No| Router[Conversion Router]
    
    Router --> SQLParser[SQL Parser]
    Router --> ScalaParser[Scala Parser]
    Router --> PySparkParser[PySpark Parser]
    
    SQLParser --> IR[Intermediate Representation]
    ScalaParser --> IR
    PySparkParser --> IR
    
    IR --> SQLGen[SQL Generator]
    IR --> ScalaGen[Scala Generator]
    IR --> PySparkGen[PySpark Generator]
    
    SQLGen --> Output[Converted Query]
    ScalaGen --> Output
    PySparkGen --> Output
    Return --> Output
```

### Module Structure

```
sql_scala_pyspark_converter/
├── __init__.py              # Public API exports (to_sql, to_scala, to_pyspark)
├── api.py                   # Main conversion functions
├── detector.py              # Language detection logic
├── config.py                # Configuration and YAML loading
├── models.py                # Intermediate representation models
├── parsers/
│   ├── __init__.py
│   ├── sql_parser.py        # SQL query parser
│   ├── scala_parser.py      # Scala Spark parser
│   └── pyspark_parser.py    # PySpark parser
├── generators/
│   ├── __init__.py
│   ├── sql_generator.py     # SQL query generator
│   ├── scala_generator.py   # Scala Spark generator
│   └── pyspark_generator.py # PySpark generator
└── exceptions.py            # Custom exception classes

tests/
├── __init__.py
├── test_api.py
├── test_detector.py
├── test_config.py
├── test_sql_parser.py
├── test_scala_parser.py
├── test_pyspark_parser.py
├── test_sql_generator.py
├── test_scala_generator.py
├── test_pyspark_generator.py
├── test_integration.py
└── fixtures/
    ├── sample_queries.py
    └── test_mappings.yaml

table_mappings.yaml          # Placeholder YAML file
README.md                    # User documentation
examples/
└── conversion_examples.ipynb # Jupyter notebook examples
```

## Components and Interfaces

### 1. Public API Layer (api.py)

The API layer provides three simple functions, one for each target language. The source language is automatically detected:

```python
def to_sql(query: str, mapping_file: str = "table_mappings.yaml") -> str:
    """
    Convert query to SQL format.
    
    Automatically detects if input is SQL, Scala, or PySpark.
    If input is already SQL, returns the input unchanged.
    """
    
def to_scala(query: str, mapping_file: str = "table_mappings.yaml") -> str:
    """
    Convert query to Scala Spark format.
    
    Automatically detects if input is SQL, Scala, or PySpark.
    If input is already Scala, returns the input unchanged.
    """
    
def to_pyspark(query: str, mapping_file: str = "table_mappings.yaml") -> str:
    """
    Convert query to PySpark format.
    
    Automatically detects if input is SQL, Scala, or PySpark.
    If input is already PySpark, returns the input unchanged.
    """

def detect_language(query: str) -> str:
    """
    Detect the language of the input query.
    
    Returns: "sql", "scala", or "pyspark"
    """
```

### 2. Language Detector (detector.py)

Automatically identifies the source language of the input query:

```python
class LanguageDetector:
    """Detects whether input is SQL, Scala, or PySpark."""
    
    def detect(self, query: str) -> str:
        """
        Analyze query and return detected language.
        
        Returns: "sql", "scala", or "pyspark"
        Raises: DetectionError if language cannot be determined
        """
        
    def _is_sql(self, query: str) -> bool:
        """Check if query matches SQL patterns."""
        
    def _is_scala(self, query: str) -> bool:
        """Check if query matches Scala Spark patterns."""
        
    def _is_pyspark(self, query: str) -> bool:
        """Check if query matches PySpark patterns."""
```

Detection heuristics:
- **SQL**: Starts with SELECT/WITH, contains FROM clause, uses SQL keywords
- **Scala**: Contains DataFrame method chains with Scala syntax (`.select()`, `$"column"`, `===`)
- **PySpark**: Contains DataFrame method chains with Python syntax (`.select()`, `col()`, `==`)

### 3. Configuration Manager (config.py)

Handles loading and validation of the YAML table mapping file:

```python
class TableMappings:
    """Manages table name mappings between SQL and Spark."""
    
    def __init__(self, yaml_path: str):
        """Load and validate table mappings from YAML file."""
        
    def get_scala_table(self, sql_table: str) -> str:
        """Get Scala table reference for SQL table name."""
        
    def get_sql_table(self, scala_table: str) -> str:
        """Get SQL table name for Scala table reference."""
        
    def validate(self) -> None:
        """Validate mapping structure and raise errors if invalid."""
```

YAML structure:
```yaml
# table_mappings.yaml - Placeholder structure
version: "1.0"
mappings:
  # SQL table name -> Scala DataFrame reference
  customers: "customerDF"
  orders: "orderDF"
  products: "productDF"
  # Add your table mappings here
```

### 4. Intermediate Representation (models.py)

Common data structures representing query operations:

```python
@dataclass
class Column:
    """Represents a column reference or expression."""
    name: str
    alias: Optional[str] = None
    expression: Optional[str] = None

@dataclass
class Table:
    """Represents a table or DataFrame reference."""
    name: str
    alias: Optional[str] = None

@dataclass
class JoinClause:
    """Represents a join operation."""
    join_type: str  # "inner", "left", "right", "full"
    table: Table
    condition: str

@dataclass
class QueryIR:
    """Intermediate representation of a query."""
    tables: List[Table]
    columns: List[Column]
    where_conditions: List[str]
    joins: List[JoinClause]
    group_by: List[str]
    order_by: List[Tuple[str, str]]  # (column, direction)
    limit: Optional[int] = None
```

### 5. Parser Components

Each parser converts source language syntax to the intermediate representation:

**SQL Parser (sql_parser.py)**
- Uses `sqlparse` library for tokenization
- Extracts SELECT, FROM, WHERE, JOIN, GROUP BY, ORDER BY clauses
- Handles subqueries and common table expressions (CTEs)
- Maps SQL table names to IR Table objects

**Scala Parser (scala_parser.py)**
- Uses regex and AST-like parsing for Scala DataFrame operations
- Recognizes method chains: `.select()`, `.filter()`, `.join()`, `.groupBy()`, `.orderBy()`
- Extracts column expressions and conditions
- Maps DataFrame variable names to IR Table objects

**PySpark Parser (pyspark_parser.py)**
- Similar to Scala parser but handles Python syntax
- Recognizes PySpark DataFrame methods
- Handles Python lambda expressions and column references
- Maps DataFrame variable names to IR Table objects

### 6. Generator Components

Each generator converts the intermediate representation to target language syntax:

**SQL Generator (sql_generator.py)**
- Constructs SELECT statements from IR
- Generates WHERE, JOIN, GROUP BY, ORDER BY clauses
- Uses table mappings to convert Scala/PySpark references back to SQL table names
- Formats output for readability

**Scala Generator (scala_generator.py)**
- Generates Scala DataFrame method chains
- Converts IR operations to `.select()`, `.filter()`, `.join()`, etc.
- Uses table mappings to get Scala DataFrame variable names
- Handles Scala-specific syntax (e.g., `$"column"`, `===`)

**PySpark Generator (pyspark_generator.py)**
- Generates PySpark DataFrame method chains
- Converts IR operations to `.select()`, `.filter()`, `.join()`, etc.
- Uses table mappings to get PySpark DataFrame variable names
- Handles Python-specific syntax (e.g., `col("column")`, `==`)

### 7. Exception Handling (exceptions.py)

Custom exceptions for clear error reporting:

```python
class ConverterError(Exception):
    """Base exception for converter errors."""

class DetectionError(ConverterError):
    """Raised when input language cannot be detected."""

class ParseError(ConverterError):
    """Raised when input query cannot be parsed."""

class MappingError(ConverterError):
    """Raised when table mapping is missing or invalid."""

class UnsupportedOperationError(ConverterError):
    """Raised when operation cannot be converted to target language."""

class ConfigurationError(ConverterError):
    """Raised when YAML configuration is invalid."""
```

## Data Models

### Table Mapping YAML Schema

```yaml
version: string (required)
mappings: dict (required)
  <sql_table_name>: <scala_dataframe_reference>
```

### Intermediate Representation Flow

1. **Input Query** → Parser → **QueryIR object**
2. **QueryIR object** + Table Mappings → Generator → **Output Query**

The IR decouples parsing from generation, allowing any source language to convert to any target language through the common representation.

## Error Handling

### Error Categories

1. **Parse Errors**: Invalid syntax in input query
   - Return clear message indicating syntax issue and location
   - Suggest valid syntax patterns

2. **Mapping Errors**: Missing table mapping in YAML
   - Return message listing missing table name
   - Suggest adding mapping to YAML file

3. **Unsupported Operation Errors**: Operation not available in target language
   - Return message explaining which operation is unsupported
   - Suggest alternative approaches if available

4. **Configuration Errors**: Invalid YAML structure
   - Return message indicating YAML validation failure
   - Show expected structure

### Error Message Format

All errors include:
- Clear description of the problem
- Location in input (line/column if applicable)
- Suggested resolution
- Example of correct usage

Example:
```
MappingError: Table 'customers' not found in table_mappings.yaml

The SQL table 'customers' does not have a mapping to a Scala DataFrame reference.

Resolution: Add the following to your table_mappings.yaml file:
  customers: "customerDF"
```

## Testing Strategy

### Test Coverage Requirements

To achieve 100% code coverage:

1. **Unit Tests** (per module)
   - Test each parser with valid and invalid inputs
   - Test each generator with various IR configurations
   - Test configuration loading with valid/invalid YAML
   - Test all exception paths

2. **Integration Tests**
   - Test complete conversion flows using to_sql(), to_scala(), to_pyspark()
   - Test language auto-detection with various query formats
   - Test same-language passthrough (e.g., SQL input to to_sql() returns unchanged)
   - Test with complex queries (joins, subqueries, aggregations)
   - Test error propagation through the full stack

3. **Edge Case Tests**
   - Empty queries
   - Queries with special characters
   - Very long queries
   - Nested operations
   - Missing optional clauses

4. **Configuration Tests**
   - Valid YAML structures
   - Invalid YAML structures
   - Missing files
   - Empty mappings

### Test Fixtures

- `sample_queries.py`: Collection of SQL, Scala, and PySpark query examples
- `test_mappings.yaml`: Test table mapping configuration
- Expected output strings for each conversion

### Coverage Tools

- Use `pytest` for test execution
- Use `pytest-cov` for coverage measurement
- Configure coverage to require 100% with no exclusions
- Generate HTML coverage reports for verification

### Test Execution

```bash
pytest --cov=sql_scala_pyspark_converter --cov-report=html --cov-report=term --cov-fail-under=100
```

## Implementation Considerations

### Parsing Strategy

- **SQL**: Use `sqlparse` library for robust SQL parsing
- **Scala/PySpark**: Use regex-based parsing for DataFrame method chains
- Focus on common operations first: SELECT, WHERE, JOIN, GROUP BY, ORDER BY
- Defer complex operations (window functions, UDFs) to future iterations

### Conversion Limitations

Initial implementation will support:
- Basic SELECT with column lists
- WHERE clauses with AND/OR conditions
- INNER, LEFT, RIGHT, FULL joins
- GROUP BY with aggregations (COUNT, SUM, AVG, MIN, MAX)
- ORDER BY with ASC/DESC

Operations explicitly not supported in v1:
- Window functions
- User-defined functions (UDFs)
- Complex subqueries beyond simple CTEs
- UNION/INTERSECT/EXCEPT operations

### Performance Considerations

- Parsing and generation should complete in < 1 second for typical queries
- YAML configuration loaded once and cached
- No external API calls or network dependencies
- Memory usage proportional to query size (no large buffers)

### Documentation Requirements

1. **README.md**
   - Installation instructions (pip install)
   - Quick start guide showing to_sql(), to_scala(), to_pyspark() usage
   - Explanation of automatic language detection
   - Configuration guide for YAML file
   - Supported operations matrix
   - Troubleshooting common errors

2. **API Documentation**
   - Comprehensive docstrings with examples for all three functions
   - Parameter descriptions with types
   - Return value descriptions
   - Exception documentation
   - Examples showing same-language passthrough behavior

3. **Example Notebook**
   - Installation and setup
   - Basic conversions using to_sql(), to_scala(), to_pyspark()
   - Demonstration of automatic language detection
   - Working with table mappings
   - Error handling examples
   - Real-world use case scenarios

### Dependencies

Minimal dependencies for simplicity:
- `pyyaml`: YAML file parsing
- `sqlparse`: SQL query parsing
- `pytest`: Testing framework
- `pytest-cov`: Coverage measurement

No heavy dependencies like full Spark installations required.
