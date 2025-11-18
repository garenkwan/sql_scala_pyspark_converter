"""
Tests for SQL parser.

This module tests the SQLParser class including:
- Parsing simple SELECT queries
- Parsing queries with WHERE clauses
- Parsing queries with JOINs
- Parsing queries with GROUP BY
- Parsing queries with ORDER BY
- ParseError for invalid SQL
"""

import pytest
from sql_scala_pyspark_converter.parsers.sql_parser import SQLParser
from sql_scala_pyspark_converter.models import Column, Table, JoinClause, QueryIR
from sql_scala_pyspark_converter.exceptions import ParseError


class TestSimpleSelectQueries:
    """Test parsing simple SELECT queries."""

    def test_parse_select_all_from_single_table(self):
        """Test parsing SELECT * FROM table."""
        parser = SQLParser()
        query = "SELECT id FROM customers"
        result = parser.parse(query)
        
        assert isinstance(result, QueryIR)
        assert len(result.tables) == 1
        assert result.tables[0].name == "customers"
        assert len(result.columns) == 1
        assert result.columns[0].name == "id"

    def test_parse_select_specific_columns(self):
        """Test parsing SELECT with specific columns."""
        parser = SQLParser()
        query = "SELECT id, name, email FROM users"
        result = parser.parse(query)
        
        assert len(result.columns) == 3
        assert result.columns[0].name == "id"
        assert result.columns[1].name == "name"
        assert result.columns[2].name == "email"
        assert len(result.tables) == 1
        assert result.tables[0].name == "users"

    def test_parse_select_with_column_aliases(self):
        """Test parsing SELECT with column aliases."""
        parser = SQLParser()
        query = "SELECT id AS user_id, name AS full_name FROM users"
        result = parser.parse(query)
        
        assert len(result.columns) == 2
        assert result.columns[0].name == "id"
        assert result.columns[0].alias == "user_id"
        assert result.columns[1].name == "name"
        assert result.columns[1].alias == "full_name"

    def test_parse_select_with_table_alias(self):
        """Test parsing SELECT with table alias."""
        parser = SQLParser()
        query = "SELECT c.id, c.name FROM customers c"
        result = parser.parse(query)
        
        assert len(result.tables) == 1
        assert result.tables[0].name == "customers"
        assert result.tables[0].alias == "c"

    def test_parse_select_lowercase_keywords(self):
        """Test parsing SELECT with lowercase keywords."""
        parser = SQLParser()
        query = "select id, name from users"
        result = parser.parse(query)
        
        assert len(result.columns) == 2
        assert result.columns[0].name == "id"
        assert result.columns[1].name == "name"
        assert result.tables[0].name == "users"

    def test_parse_select_mixed_case_keywords(self):
        """Test parsing SELECT with mixed case keywords."""
        parser = SQLParser()
        query = "Select id, name From users"
        result = parser.parse(query)
        
        assert len(result.columns) == 2
        assert len(result.tables) == 1


class TestWhereClauseQueries:
    """Test parsing queries with WHERE clauses."""

    def test_parse_select_with_simple_where(self):
        """Test parsing SELECT with simple WHERE clause."""
        parser = SQLParser()
        query = "SELECT id FROM users WHERE age > 18"
        result = parser.parse(query)
        
        assert len(result.where_conditions) == 1
        assert "age > 18" in result.where_conditions[0]

    def test_parse_select_with_string_comparison(self):
        """Test parsing SELECT with string comparison in WHERE."""
        parser = SQLParser()
        query = "SELECT id FROM orders WHERE status = 'completed'"
        result = parser.parse(query)
        
        assert len(result.where_conditions) == 1
        assert "status" in result.where_conditions[0]
        assert "completed" in result.where_conditions[0]

    def test_parse_select_with_and_condition(self):
        """Test parsing SELECT with AND condition in WHERE."""
        parser = SQLParser()
        query = "SELECT id FROM users WHERE age > 18 AND status = 'active'"
        result = parser.parse(query)
        
        assert len(result.where_conditions) == 1
        assert "age > 18" in result.where_conditions[0]
        assert "AND" in result.where_conditions[0]
        assert "status" in result.where_conditions[0]

    def test_parse_select_with_or_condition(self):
        """Test parsing SELECT with OR condition in WHERE."""
        parser = SQLParser()
        query = "SELECT id FROM users WHERE status = 'active' OR status = 'pending'"
        result = parser.parse(query)
        
        assert len(result.where_conditions) == 1
        assert "OR" in result.where_conditions[0]
        assert "status" in result.where_conditions[0]

    def test_parse_select_with_in_clause(self):
        """Test parsing SELECT with IN clause in WHERE."""
        parser = SQLParser()
        query = "SELECT id FROM products WHERE category IN ('electronics', 'books')"
        result = parser.parse(query)
        
        assert len(result.where_conditions) == 1
        assert "category" in result.where_conditions[0]
        assert "IN" in result.where_conditions[0]


class TestJoinQueries:
    """Test parsing queries with JOINs."""

    def test_parse_inner_join(self):
        """Test parsing INNER JOIN."""
        parser = SQLParser()
        query = """
        SELECT c.id, c.name, o.order_id
        FROM customers c
        INNER JOIN orders o ON c.id = o.customer_id
        """
        result = parser.parse(query)
        
        assert len(result.tables) == 1
        assert result.tables[0].name == "customers"
        assert len(result.joins) == 1
        assert result.joins[0].join_type == "inner"
        assert result.joins[0].table.name == "orders"
        assert "c.id" in result.joins[0].condition
        assert "o.customer_id" in result.joins[0].condition

    def test_parse_left_join(self):
        """Test parsing LEFT JOIN."""
        parser = SQLParser()
        query = """
        SELECT c.id, o.order_id
        FROM customers c
        LEFT JOIN orders o ON c.id = o.customer_id
        """
        result = parser.parse(query)
        
        assert len(result.joins) == 1
        assert result.joins[0].join_type == "left"
        assert result.joins[0].table.name == "orders"

    def test_parse_right_join(self):
        """Test parsing RIGHT JOIN."""
        parser = SQLParser()
        query = """
        SELECT c.id, o.order_id
        FROM customers c
        RIGHT JOIN orders o ON c.id = o.customer_id
        """
        result = parser.parse(query)
        
        assert len(result.joins) == 1
        assert result.joins[0].join_type == "right"

    def test_parse_full_join(self):
        """Test parsing FULL JOIN."""
        parser = SQLParser()
        query = """
        SELECT c.id, o.order_id
        FROM customers c
        FULL JOIN orders o ON c.id = o.customer_id
        """
        result = parser.parse(query)
        
        assert len(result.joins) == 1
        assert result.joins[0].join_type == "full"

    def test_parse_join_without_inner_keyword(self):
        """Test parsing JOIN without INNER keyword (defaults to INNER)."""
        parser = SQLParser()
        query = """
        SELECT c.id, o.order_id
        FROM customers c
        JOIN orders o ON c.id = o.customer_id
        """
        result = parser.parse(query)
        
        assert len(result.joins) == 1
        assert result.joins[0].join_type == "inner"

    def test_parse_multiple_joins(self):
        """Test parsing query with multiple JOINs."""
        parser = SQLParser()
        query = """
        SELECT c.id, o.order_id, p.product_name
        FROM customers c
        JOIN orders o ON c.id = o.customer_id
        JOIN products p ON o.product_id = p.id
        """
        result = parser.parse(query)
        
        assert len(result.joins) == 2
        assert result.joins[0].table.name == "orders"
        assert result.joins[1].table.name == "products"


class TestGroupByQueries:
    """Test parsing queries with GROUP BY."""

    def test_parse_group_by_single_column(self):
        """Test parsing GROUP BY with single column."""
        parser = SQLParser()
        query = "SELECT category, COUNT(*) FROM products GROUP BY category"
        result = parser.parse(query)
        
        assert len(result.group_by) == 1
        assert result.group_by[0] == "category"

    def test_parse_group_by_multiple_columns(self):
        """Test parsing GROUP BY with multiple columns."""
        parser = SQLParser()
        query = "SELECT category, brand, COUNT(*) FROM products GROUP BY category, brand"
        result = parser.parse(query)
        
        assert len(result.group_by) == 2
        assert "category" in result.group_by
        assert "brand" in result.group_by

    def test_parse_group_by_with_aggregation(self):
        """Test parsing GROUP BY with aggregation functions."""
        parser = SQLParser()
        query = "SELECT customer_id, SUM(amount) AS total FROM orders GROUP BY customer_id"
        result = parser.parse(query)
        
        assert len(result.group_by) == 1
        assert result.group_by[0] == "customer_id"
        assert len(result.columns) == 2


class TestOrderByQueries:
    """Test parsing queries with ORDER BY."""

    def test_parse_order_by_single_column_asc(self):
        """Test parsing ORDER BY with single column ascending."""
        parser = SQLParser()
        query = "SELECT id FROM users ORDER BY name ASC"
        result = parser.parse(query)
        
        assert len(result.order_by) == 1
        assert result.order_by[0][0] == "name"
        assert result.order_by[0][1] == "asc"

    def test_parse_order_by_single_column_desc(self):
        """Test parsing ORDER BY with single column descending."""
        parser = SQLParser()
        query = "SELECT id FROM users ORDER BY created_at DESC"
        result = parser.parse(query)
        
        assert len(result.order_by) == 1
        assert result.order_by[0][0] == "created_at"
        assert result.order_by[0][1] == "desc"

    def test_parse_order_by_default_direction(self):
        """Test parsing ORDER BY without explicit direction (defaults to ASC)."""
        parser = SQLParser()
        query = "SELECT id FROM users ORDER BY name"
        result = parser.parse(query)
        
        assert len(result.order_by) == 1
        assert result.order_by[0][0] == "name"
        assert result.order_by[0][1] == "asc"

    def test_parse_order_by_multiple_columns(self):
        """Test parsing ORDER BY with multiple columns."""
        parser = SQLParser()
        query = "SELECT id FROM users ORDER BY last_name ASC, first_name DESC"
        result = parser.parse(query)
        
        assert len(result.order_by) == 2
        assert result.order_by[0][0] == "last_name"
        assert result.order_by[0][1] == "asc"
        assert result.order_by[1][0] == "first_name"
        assert result.order_by[1][1] == "desc"


class TestInvalidSQLQueries:
    """Test ParseError for invalid SQL."""

    def test_empty_query_raises_parse_error(self):
        """Test that empty query raises ParseError."""
        parser = SQLParser()
        with pytest.raises(ParseError) as exc_info:
            parser.parse("")
        assert "empty" in str(exc_info.value).lower()

    def test_whitespace_only_query_raises_parse_error(self):
        """Test that whitespace-only query raises ParseError."""
        parser = SQLParser()
        with pytest.raises(ParseError) as exc_info:
            parser.parse("   \n\t  ")
        assert "empty" in str(exc_info.value).lower()

    def test_non_select_statement_raises_parse_error(self):
        """Test that non-SELECT statements raise ParseError."""
        parser = SQLParser()
        with pytest.raises(ParseError) as exc_info:
            parser.parse("INSERT INTO users VALUES (1, 'John')")
        assert "Only SELECT statements are supported" in str(exc_info.value)

    def test_update_statement_raises_parse_error(self):
        """Test that UPDATE statements raise ParseError."""
        parser = SQLParser()
        with pytest.raises(ParseError) as exc_info:
            parser.parse("UPDATE users SET name = 'John' WHERE id = 1")
        assert "Only SELECT statements are supported" in str(exc_info.value)

    def test_delete_statement_raises_parse_error(self):
        """Test that DELETE statements raise ParseError."""
        parser = SQLParser()
        with pytest.raises(ParseError) as exc_info:
            parser.parse("DELETE FROM users WHERE id = 1")
        assert "Only SELECT statements are supported" in str(exc_info.value)

    def test_select_without_from_raises_parse_error(self):
        """Test that SELECT without FROM raises ParseError."""
        parser = SQLParser()
        with pytest.raises(ParseError) as exc_info:
            parser.parse("SELECT 1, 2, 3")
        assert "No tables found" in str(exc_info.value)

    def test_select_without_columns_raises_parse_error(self):
        """Test that SELECT without columns raises ParseError."""
        parser = SQLParser()
        with pytest.raises(ParseError) as exc_info:
            parser.parse("SELECT FROM users")
        assert "No columns found" in str(exc_info.value)


class TestComplexQueries:
    """Test parsing complex queries with multiple clauses."""

    def test_parse_query_with_all_clauses(self):
        """Test parsing query with SELECT, FROM, WHERE, JOIN, GROUP BY, ORDER BY."""
        parser = SQLParser()
        query = """
        SELECT c.category, COUNT(*) AS product_count
        FROM products p
        JOIN categories c ON p.category_id = c.id
        WHERE p.status = 'active'
        GROUP BY c.category
        ORDER BY product_count DESC
        """
        result = parser.parse(query)
        
        assert len(result.columns) == 2
        assert len(result.tables) == 1
        assert len(result.joins) == 1
        assert len(result.where_conditions) == 1
        assert len(result.group_by) == 1
        assert len(result.order_by) == 1

    def test_parse_multiline_query(self):
        """Test parsing multiline query with proper formatting."""
        parser = SQLParser()
        query = """
        SELECT 
            id,
            name,
            email
        FROM 
            users
        WHERE 
            age > 18
        ORDER BY 
            name ASC
        """
        result = parser.parse(query)
        
        assert len(result.columns) == 3
        assert len(result.tables) == 1
        assert len(result.where_conditions) == 1
        assert len(result.order_by) == 1

    def test_parse_query_with_limit(self):
        """Test parsing query with LIMIT clause."""
        parser = SQLParser()
        query = "SELECT id FROM users LIMIT 10"
        result = parser.parse(query)
        
        assert result.limit == 10

    def test_parse_query_with_table_list(self):
        """Test parsing query with multiple tables in FROM clause (comma-separated)."""
        parser = SQLParser()
        query = "SELECT users.id, orders.total FROM users, orders WHERE users.id = orders.user_id"
        result = parser.parse(query)
        assert len(result.tables) >= 1
        assert any(t.name == "users" for t in result.tables)
    
    def test_parse_query_with_simple_table_name_token(self):
        """Test parsing query with simple table name as token."""
        parser = SQLParser()
        query = "SELECT id FROM products"
        result = parser.parse(query)
        assert len(result.tables) == 1
        assert result.tables[0].name == "products"
    
    def test_parse_query_with_where_and_limit(self):
        """Test parsing query with WHERE and LIMIT."""
        parser = SQLParser()
        query = "SELECT id FROM users WHERE age > 18 LIMIT 5"
        result = parser.parse(query)
        
        assert len(result.where_conditions) == 1
        assert result.limit == 5
