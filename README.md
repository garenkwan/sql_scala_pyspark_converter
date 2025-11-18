# SQL/Scala/PySpark Query Converter

A Python module for converting queries between SQL, Scala Spark, and PySpark formats. Perfect for data analysts working in Jupyter notebooks who need to translate queries between different Spark execution environments.

## Features

- **Automatic Language Detection**: Automatically detects whether your input is SQL, Scala, or PySpark
- **Bidirectional Conversion**: Convert between any combination of SQL, Scala Spark, and PySpark
- **Simple API**: Three intuitive functions (`to_sql()`, `to_scala()`, `to_pyspark()`)
- **Smart Passthrough**: If input is already in the target language, it's returned unchanged
- **Configurable Mappings**: Externalized table name mappings via YAML configuration
- **Comprehensive Error Handling**: Clear, actionable error messages with resolution suggestions
- **100% Test Coverage**: Thoroughly tested with extensive unit and integration tests

## Installation

### Using pip

```bash
pip install sql-scala-pyspark-converter
```

### From source

```bash
git clone <repository-url>
cd sql-scala-pyspark-converter
pip install -e .
```

### Requirements

- Python 3.12.8 or higher
- Dependencies (automatically installed):
  - `pyyaml>=6.0`
  - `sqlparse>=0.4.0`

## Quick Start

### Basic Usage

```python
from sql_scala_pyspark_converter import to_sql, to_scala, to_pyspark

# Convert SQL to Scala
sql_query = "SELECT id, name FROM customers WHERE status = 'active'"
scala_code = to_scala(sql_query)
print(scala_code)
# Output:
# customerDF.
#   select($"id", $"name").
#   filter($"status" === "active")

# Convert Scala to PySpark
scala_query = 'orderDF.select($"order_id", $"total").filter($"total" > 100)'
pyspark_code = to_pyspark(scala_query)
print(pyspark_code)
# Output:
# order_df.\
#   select(col("order_id"), col("total")).\
#   filter(col("total") > 100)

# Convert PySpark to SQL
pyspark_query = 'product_df.select(col("product_id"), col("price")).filter(col("price") < 50)'
sql_code = to_sql(pyspark_query)
print(sql_code)
# Output:
# SELECT product_id, price
# FROM products
# WHERE price < 50
```

### Automatic Language Detection

The converter automatically detects the source language, so you don't need to specify it:

```python
from sql_scala_pyspark_converter import detect_language

# Detect SQL
query1 = "SELECT * FROM customers"
print(detect_language(query1))  # Output: 'sql'

# Detect Scala
query2 = 'df.select($"id")'
print(detect_language(query2))  # Output: 'scala'

# Detect PySpark
query3 = 'df.select(col("id"))'
print(detect_language(query3))  # Output: 'pyspark'
```

### Using in Jupyter Notebooks

```python
# Import the converter
from sql_scala_pyspark_converter import to_sql, to_scala, to_pyspark

# Convert your queries interactively
sql = """
SELECT c.customer_id, c.name, COUNT(o.order_id) as order_count
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id
GROUP BY c.customer_id, c.name
ORDER BY order_count DESC
"""

# Get Scala version
scala_version = to_scala(sql)
print(scala_version)

# Get PySpark version
pyspark_version = to_pyspark(sql)
print(pyspark_version)
```

## Configuration

### Table Mappings

The converter uses a YAML configuration file to map SQL table names to DataFrame variable references. By default, it looks for `table_mappings.yaml` in your current directory.

#### Creating the Configuration File

Create a file named `table_mappings.yaml`:

```yaml
version: "1.0"

mappings:
  # SQL table name -> DataFrame reference
  customers: "customerDF"
  orders: "orderDF"
  products: "productDF"
  order_items: "orderItemDF"
```

#### Using a Custom Configuration File

You can specify a custom path to your mappings file:

```python
from sql_scala_pyspark_converter import to_scala

sql_query = "SELECT * FROM customers"
scala_code = to_scala(sql_query, mapping_file="config/my_mappings.yaml")
```

#### Configuration File Structure

- **version** (required): Configuration file version (currently "1.0")
- **mappings** (required): Dictionary mapping SQL table names to DataFrame variable names
  - Keys: SQL table names (lowercase, as they appear in SQL queries)
  - Values: DataFrame variable references (as they appear in Scala/PySpark code)

## Supported Operations

### Conversion Matrix

| Source → Target | SQL | Scala | PySpark |
|----------------|-----|-------|---------|
| **SQL**        | ✓ (passthrough) | ✓ | ✓ |
| **Scala**      | ✓ | ✓ (passthrough) | ✓ |
| **PySpark**    | ✓ | ✓ | ✓ (passthrough) |

### Supported Query Operations

| Operation | SQL | Scala | PySpark | Notes |
|-----------|-----|-------|---------|-------|
| **SELECT** | ✓ | ✓ | ✓ | Column selection and aliases |
| **WHERE/FILTER** | ✓ | ✓ | ✓ | Conditions with AND/OR |
| **JOIN** | ✓ | ✓ | ✓ | INNER, LEFT, RIGHT, FULL |
| **GROUP BY** | ✓ | ✓ | ✓ | With aggregations |
| **ORDER BY** | ✓ | ✓ | ✓ | ASC/DESC sorting |
| **Aggregations** | ✓ | ✓ | ✓ | COUNT, SUM, AVG, MIN, MAX |

### Currently Not Supported

The following operations are not supported in the current version:

- Window functions (OVER, PARTITION BY)
- User-defined functions (UDFs)
- Complex subqueries beyond simple CTEs
- UNION/INTERSECT/EXCEPT operations
- CASE/WHEN expressions
- DISTINCT operations

## Examples

### Example 1: Simple SELECT with WHERE

```python
from sql_scala_pyspark_converter import to_sql, to_scala, to_pyspark

# SQL to Scala
sql = "SELECT id, name, email FROM customers WHERE status = 'active'"
print(to_scala(sql))
# customerDF.
#   select($"id", $"name", $"email").
#   filter($"status" === "active")

# SQL to PySpark
print(to_pyspark(sql))
# customer_df.\
#   select(col("id"), col("name"), col("email")).\
#   filter(col("status") == "active")
```

### Example 2: JOIN Operations

```python
# SQL with JOIN
sql = """
SELECT c.name, o.order_id, o.total
FROM customers c
INNER JOIN orders o ON c.customer_id = o.customer_id
WHERE o.total > 100
"""

# Convert to Scala
scala = to_scala(sql)
print(scala)
# customerDF.
#   join(orderDF, $"customer_id" === $"customer_id", "inner").
#   select($"name", $"order_id", $"total").
#   filter($"total" > 100)

# Convert to PySpark
pyspark = to_pyspark(sql)
print(pyspark)
# customer_df.\
#   join(order_df, col("customer_id") == col("customer_id"), "inner").\
#   select(col("name"), col("order_id"), col("total")).\
#   filter(col("total") > 100)
```

### Example 3: GROUP BY with Aggregations

```python
# SQL with aggregation
sql = """
SELECT customer_id, COUNT(*) as order_count, SUM(total) as total_spent
FROM orders
GROUP BY customer_id
ORDER BY total_spent DESC
"""

# Convert to Scala
scala = to_scala(sql)
print(scala)
# orderDF.
#   groupBy($"customer_id").
#   agg(count("*").as("order_count"), sum($"total").as("total_spent")).
#   orderBy($"total_spent".desc)

# Convert to PySpark
pyspark = to_pyspark(sql)
print(pyspark)
# order_df.\
#   groupBy(col("customer_id")).\
#   agg(count("*").alias("order_count"), sum(col("total")).alias("total_spent")).\
#   orderBy(col("total_spent").desc())
```

### Example 4: Converting Between Scala and PySpark

```python
# Scala to PySpark
scala_query = '''
customerDF.
  select($"customer_id", $"name").
  filter($"status" === "premium" && $"age" > 25).
  orderBy($"name".asc)
'''

pyspark = to_pyspark(scala_query)
print(pyspark)
# customer_df.\
#   select(col("customer_id"), col("name")).\
#   filter((col("status") == "premium") & (col("age") > 25)).\
#   orderBy(col("name").asc())

# PySpark to Scala
pyspark_query = '''
product_df.\
  select(col("product_id"), col("price")).\
  filter((col("category") == "electronics") | (col("price") < 100))
'''

scala = to_scala(pyspark_query)
print(scala)
# productDF.
#   select($"product_id", $"price").
#   filter(($"category" === "electronics") || ($"price" < 100))
```

## Error Handling

The converter provides clear, actionable error messages for common issues:

### Missing Table Mapping

```python
from sql_scala_pyspark_converter import to_scala, MappingError

try:
    sql = "SELECT * FROM unknown_table"
    scala = to_scala(sql)
except MappingError as e:
    print(e)
    # MappingError: Table 'unknown_table' not found in table_mappings.yaml
    # 
    # The SQL table 'unknown_table' does not have a mapping to a DataFrame reference.
    # 
    # Resolution: Add the following to your table_mappings.yaml file:
    #   unknown_table: "unknownTableDF"
```

### Invalid Configuration File

```python
from sql_scala_pyspark_converter import to_scala, ConfigurationError

try:
    scala = to_scala(sql, mapping_file="invalid.yaml")
except ConfigurationError as e:
    print(e)
    # ConfigurationError: Failed to load table mappings from 'invalid.yaml'
    # 
    # The configuration file could not be loaded or is malformed.
    # 
    # Resolution: Ensure the file exists and contains valid YAML with the structure:
    #   version: "1.0"
    #   mappings:
    #     table_name: "dataFrameRef"
```

### Parse Errors

```python
from sql_scala_pyspark_converter import to_sql, ParseError

try:
    invalid_scala = "this is not valid scala code"
    sql = to_sql(invalid_scala)
except ParseError as e:
    print(e)
    # ParseError: Failed to parse Scala query
    # 
    # The input does not contain valid Scala DataFrame operations.
    # 
    # Resolution: Ensure your Scala code uses DataFrame methods like:
    #   df.select($"column").filter($"condition" === value)
```

### Language Detection Errors

```python
from sql_scala_pyspark_converter import to_sql, DetectionError

try:
    ambiguous = "some random text"
    sql = to_sql(ambiguous)
except DetectionError as e:
    print(e)
    # DetectionError: Could not detect query language
    # 
    # The input does not match SQL, Scala, or PySpark patterns.
    # 
    # Resolution: Ensure your input is a valid query in one of the supported formats.
```

## Troubleshooting

### Common Issues

#### Issue: "Table 'X' not found in table_mappings.yaml"

**Cause**: The SQL table name doesn't have a corresponding DataFrame mapping.

**Solution**: Add the table mapping to your `table_mappings.yaml` file:
```yaml
mappings:
  your_table_name: "yourTableDF"
```

#### Issue: "Could not detect query language"

**Cause**: The input doesn't match recognizable patterns for SQL, Scala, or PySpark.

**Solution**: 
- Ensure your query uses standard syntax
- For SQL: Must contain SELECT and FROM keywords
- For Scala: Must use DataFrame methods with Scala syntax (`$"column"`, `===`)
- For PySpark: Must use DataFrame methods with Python syntax (`col("column")`, `==`)

#### Issue: "Failed to parse [language] query"

**Cause**: The query has syntax errors or uses unsupported operations.

**Solution**:
- Check for syntax errors in your query
- Verify you're using supported operations (see Supported Operations section)
- Simplify complex queries and convert in stages

#### Issue: "Unsupported operation"

**Cause**: The query uses operations that cannot be converted to the target language.

**Solution**:
- Review the Supported Operations section
- Consider breaking the query into multiple steps
- Some operations may need to be handled manually

### Getting Help

If you encounter issues not covered here:

1. Check that your Python version is 3.12.8 or higher
2. Verify your dependencies are up to date: `pip install --upgrade sql-scala-pyspark-converter`
3. Review the examples in this README
4. Check the error message for specific resolution suggestions

## API Reference

### Main Functions

#### `to_sql(query, mapping_file="table_mappings.yaml")`

Convert query to SQL format.

**Parameters:**
- `query` (str): Input query in SQL, Scala, or PySpark format
- `mapping_file` (str, optional): Path to YAML configuration file

**Returns:** SQL query string

**Raises:** `DetectionError`, `ParseError`, `MappingError`, `ConfigurationError`, `UnsupportedOperationError`

#### `to_scala(query, mapping_file="table_mappings.yaml")`

Convert query to Scala Spark format.

**Parameters:**
- `query` (str): Input query in SQL, Scala, or PySpark format
- `mapping_file` (str, optional): Path to YAML configuration file

**Returns:** Scala Spark DataFrame code string

**Raises:** `DetectionError`, `ParseError`, `MappingError`, `ConfigurationError`, `UnsupportedOperationError`

#### `to_pyspark(query, mapping_file="table_mappings.yaml")`

Convert query to PySpark format.

**Parameters:**
- `query` (str): Input query in SQL, Scala, or PySpark format
- `mapping_file` (str, optional): Path to YAML configuration file

**Returns:** PySpark DataFrame code string

**Raises:** `DetectionError`, `ParseError`, `MappingError`, `ConfigurationError`, `UnsupportedOperationError`

#### `detect_language(query)`

Detect the language of the input query.

**Parameters:**
- `query` (str): Input query string

**Returns:** Detected language: `"sql"`, `"scala"`, or `"pyspark"`

**Raises:** `DetectionError`

### Exception Classes

All exceptions inherit from `ConverterError`:

- **`ConverterError`**: Base exception for all converter errors
- **`DetectionError`**: Language detection failed
- **`ParseError`**: Query parsing failed
- **`MappingError`**: Table mapping not found
- **`ConfigurationError`**: Configuration file is invalid
- **`UnsupportedOperationError`**: Operation cannot be converted

## Development

### Running Tests

```bash
# Install development dependencies
pip install -e ".[dev]"

# Run tests with coverage
pytest --cov=sql_scala_pyspark_converter --cov-report=html --cov-report=term

# View coverage report
open htmlcov/index.html
```

### Project Structure

```
sql_scala_pyspark_converter/
├── __init__.py              # Public API exports
├── api.py                   # Main conversion functions
├── detector.py              # Language detection
├── config.py                # Configuration management
├── models.py                # Intermediate representation
├── exceptions.py            # Custom exceptions
├── parsers/
│   ├── sql_parser.py        # SQL parser
│   ├── scala_parser.py      # Scala parser
│   └── pyspark_parser.py    # PySpark parser
└── generators/
    ├── sql_generator.py     # SQL generator
    ├── scala_generator.py   # Scala generator
    └── pyspark_generator.py # PySpark generator
```

## License

[Your License Here]

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Version History

### 0.1.0 (Current)
- Initial release
- Support for SQL, Scala, and PySpark conversions
- Automatic language detection
- YAML-based table mappings
- 100% test coverage
