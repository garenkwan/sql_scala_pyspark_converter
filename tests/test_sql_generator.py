"""
Tests for SQL generator.

This module tests the SQLGenerator class including:
- Generating SELECT statements
- Generating WHERE clauses
- Generating JOIN clauses
- Generating GROUP BY clauses
- Generating ORDER BY clauses
- Table name mapping from Scala/PySpark to SQL
"""

import pytest
import tempfile
import os

from sql_scala_pyspark_converter.generators.sql_generator import SQLGenerator
from sql_scala_pyspark_converter.models import Column, Table, JoinClause, QueryIR
from sql_scala_pyspark_converter.config import TableMappings


class TestSelectStatements:
    """Test generating SELECT statements."""

    def test_generate_simple_select(self):
        """Test generating simple SELECT statement."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id"), Column("name")],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "SELECT id, name" in result
        assert "FROM users" in result

    def test_generate_select_with_column_aliases(self):
        """Test generating SELECT with column aliases."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[
                Column("id", alias="user_id"),
                Column("name", alias="full_name")
            ],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "SELECT id AS user_id, name AS full_name" in result
        assert "FROM users" in result

    def test_generate_select_with_expressions(self):
        """Test generating SELECT with column expressions."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("orders")],
            columns=[
                Column("customer_id"),
                Column("total", expression="SUM(amount)")
            ],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "SELECT customer_id, SUM(amount)" in result

    def test_generate_select_with_expression_and_alias(self):
        """Test generating SELECT with expression and alias."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("orders")],
            columns=[
                Column("total", expression="COUNT(*)", alias="order_count")
            ],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "SELECT COUNT(*) AS order_count" in result

    def test_generate_select_all_when_no_columns(self):
        """Test generating SELECT * when no columns specified."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "SELECT *" in result
        assert "FROM users" in result

    def test_generate_select_with_table_alias(self):
        """Test generating SELECT with table alias."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("customers", alias="c")],
            columns=[Column("id"), Column("name")],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "FROM customers AS c" in result


class TestWhereClause:
    """Test generating WHERE clauses."""

    def test_generate_where_with_single_condition(self):
        """Test generating WHERE with single condition."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id")],
            where_conditions=["age > 18"],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "WHERE (age > 18)" in result

    def test_generate_where_with_multiple_conditions(self):
        """Test generating WHERE with multiple conditions joined by AND."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id")],
            where_conditions=["age > 18", "status = 'active'"],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "WHERE (age > 18) AND (status = 'active')" in result

    def test_generate_where_with_string_comparison(self):
        """Test generating WHERE with string comparison."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("orders")],
            columns=[Column("id")],
            where_conditions=["status = 'completed'"],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "WHERE (status = 'completed')" in result

    def test_generate_no_where_when_empty(self):
        """Test that no WHERE clause is generated when conditions are empty."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "WHERE" not in result


class TestJoinClauses:
    """Test generating JOIN clauses."""

    def test_generate_inner_join(self):
        """Test generating INNER JOIN."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("customers", alias="c")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[
                JoinClause("inner", Table("orders", alias="o"), "c.id = o.customer_id")
            ],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "INNER JOIN orders AS o ON c.id = o.customer_id" in result

    def test_generate_left_join(self):
        """Test generating LEFT JOIN."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("customers")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[
                JoinClause("left", Table("orders"), "customers.id = orders.customer_id")
            ],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "LEFT JOIN orders ON customers.id = orders.customer_id" in result

    def test_generate_right_join(self):
        """Test generating RIGHT JOIN."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("customers")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[
                JoinClause("right", Table("orders"), "customers.id = orders.customer_id")
            ],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "RIGHT JOIN orders ON customers.id = orders.customer_id" in result

    def test_generate_full_join(self):
        """Test generating FULL OUTER JOIN."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("customers")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[
                JoinClause("full", Table("orders"), "customers.id = orders.customer_id")
            ],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "FULL OUTER JOIN orders ON customers.id = orders.customer_id" in result

    def test_generate_multiple_joins(self):
        """Test generating multiple JOIN clauses."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("customers", alias="c")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[
                JoinClause("inner", Table("orders", alias="o"), "c.id = o.customer_id"),
                JoinClause("inner", Table("products", alias="p"), "o.product_id = p.id")
            ],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "INNER JOIN orders AS o ON c.id = o.customer_id" in result
        assert "INNER JOIN products AS p ON o.product_id = p.id" in result

    def test_generate_join_with_left_outer_variant(self):
        """Test generating LEFT JOIN with left_outer variant."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("customers")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[
                JoinClause("left_outer", Table("orders"), "customers.id = orders.customer_id")
            ],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "LEFT JOIN orders ON customers.id = orders.customer_id" in result


class TestGroupByClause:
    """Test generating GROUP BY clauses."""

    def test_generate_group_by_single_column(self):
        """Test generating GROUP BY with single column."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("products")],
            columns=[Column("category"), Column("count", expression="COUNT(*)")],
            where_conditions=[],
            joins=[],
            group_by=["category"],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "GROUP BY category" in result

    def test_generate_group_by_multiple_columns(self):
        """Test generating GROUP BY with multiple columns."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("products")],
            columns=[Column("category"), Column("brand")],
            where_conditions=[],
            joins=[],
            group_by=["category", "brand"],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "GROUP BY category, brand" in result

    def test_generate_no_group_by_when_empty(self):
        """Test that no GROUP BY clause is generated when empty."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("products")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "GROUP BY" not in result


class TestOrderByClause:
    """Test generating ORDER BY clauses."""

    def test_generate_order_by_single_column_asc(self):
        """Test generating ORDER BY with single column ascending."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[("name", "asc")]
        )
        
        result = generator.generate(query_ir)
        
        assert "ORDER BY name ASC" in result

    def test_generate_order_by_single_column_desc(self):
        """Test generating ORDER BY with single column descending."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[("created_at", "desc")]
        )
        
        result = generator.generate(query_ir)
        
        assert "ORDER BY created_at DESC" in result

    def test_generate_order_by_multiple_columns(self):
        """Test generating ORDER BY with multiple columns."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[("last_name", "asc"), ("first_name", "desc")]
        )
        
        result = generator.generate(query_ir)
        
        assert "ORDER BY last_name ASC, first_name DESC" in result

    def test_generate_order_by_with_none_direction(self):
        """Test generating ORDER BY with None direction defaults to ASC."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[("name", None)]
        )
        
        result = generator.generate(query_ir)
        
        assert "ORDER BY name ASC" in result

    def test_generate_no_order_by_when_empty(self):
        """Test that no ORDER BY clause is generated when empty."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "ORDER BY" not in result


class TestTableNameMapping:
    """Test table name mapping from Scala/PySpark to SQL."""

    def test_generate_with_table_mappings(self):
        """Test generating SQL with table name mappings."""
        # Create temporary YAML file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings:\n')
            f.write('  customers: "customerDF"\n')
            f.write('  orders: "orderDF"\n')
            temp_path = f.name
        
        try:
            mappings = TableMappings(temp_path)
            generator = SQLGenerator(mappings)
            
            query_ir = QueryIR(
                tables=[Table("customerDF")],
                columns=[Column("id")],
                where_conditions=[],
                joins=[],
                group_by=[],
                order_by=[]
            )
            
            result = generator.generate(query_ir)
            
            assert "FROM customers" in result
        finally:
            os.unlink(temp_path)

    def test_generate_with_join_table_mappings(self):
        """Test generating SQL with table mappings in JOIN clauses."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings:\n')
            f.write('  customers: "customerDF"\n')
            f.write('  orders: "orderDF"\n')
            temp_path = f.name
        
        try:
            mappings = TableMappings(temp_path)
            generator = SQLGenerator(mappings)
            
            query_ir = QueryIR(
                tables=[Table("customerDF", alias="c")],
                columns=[Column("id")],
                where_conditions=[],
                joins=[
                    JoinClause("inner", Table("orderDF", alias="o"), "c.id = o.customer_id")
                ],
                group_by=[],
                order_by=[]
            )
            
            result = generator.generate(query_ir)
            
            assert "FROM customers AS c" in result
            assert "INNER JOIN orders AS o ON c.id = o.customer_id" in result
        finally:
            os.unlink(temp_path)

    def test_generate_without_mappings_uses_table_name_as_is(self):
        """Test that without mappings, table names are used as-is."""
        generator = SQLGenerator()
        
        query_ir = QueryIR(
            tables=[Table("customerDF")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "FROM customerDF" in result

    def test_generate_with_unmapped_table_uses_name_as_is(self):
        """Test that unmapped tables use their name as-is."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings:\n')
            f.write('  customers: "customerDF"\n')
            temp_path = f.name
        
        try:
            mappings = TableMappings(temp_path)
            generator = SQLGenerator(mappings)
            
            query_ir = QueryIR(
                tables=[Table("unknownDF")],
                columns=[Column("id")],
                where_conditions=[],
                joins=[],
                group_by=[],
                order_by=[]
            )
            
            result = generator.generate(query_ir)
            
            assert "FROM unknownDF" in result
        finally:
            os.unlink(temp_path)


class TestLimitClause:
    """Test generating LIMIT clauses."""

    def test_generate_limit(self):
        """Test generating LIMIT clause."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[],
            limit=10
        )
        
        result = generator.generate(query_ir)
        
        assert "LIMIT 10" in result

    def test_generate_no_limit_when_none(self):
        """Test that no LIMIT clause is generated when None."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[],
            limit=None
        )
        
        result = generator.generate(query_ir)
        
        assert "LIMIT" not in result


class TestComplexQueries:
    """Test generating complex queries with multiple clauses."""

    def test_generate_query_with_all_clauses(self):
        """Test generating query with all clauses."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("customers", alias="c")],
            columns=[
                Column("category"),
                Column("count", expression="COUNT(*)", alias="product_count")
            ],
            where_conditions=["c.status = 'active'"],
            joins=[
                JoinClause("inner", Table("orders", alias="o"), "c.id = o.customer_id")
            ],
            group_by=["category"],
            order_by=[("product_count", "desc")],
            limit=100
        )
        
        result = generator.generate(query_ir)
        
        assert "SELECT category, COUNT(*) AS product_count" in result
        assert "FROM customers AS c" in result
        assert "INNER JOIN orders AS o ON c.id = o.customer_id" in result
        assert "WHERE (c.status = 'active')" in result
        assert "GROUP BY category" in result
        assert "ORDER BY product_count DESC" in result
        assert "LIMIT 100" in result

    def test_generate_query_with_multiple_joins_and_conditions(self):
        """Test generating query with multiple joins and conditions."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("customers", alias="c")],
            columns=[Column("id"), Column("name")],
            where_conditions=["c.age > 18", "c.country = 'US'"],
            joins=[
                JoinClause("left", Table("orders", alias="o"), "c.id = o.customer_id"),
                JoinClause("inner", Table("products", alias="p"), "o.product_id = p.id")
            ],
            group_by=[],
            order_by=[("name", "asc")],
            limit=50
        )
        
        result = generator.generate(query_ir)
        
        assert "LEFT JOIN orders AS o ON c.id = o.customer_id" in result
        assert "INNER JOIN products AS p ON o.product_id = p.id" in result
        assert "WHERE (c.age > 18) AND (c.country = 'US')" in result
        assert "ORDER BY name ASC" in result
        assert "LIMIT 50" in result

    def test_generate_formatted_multiline_output(self):
        """Test that generated SQL is formatted with newlines."""
        generator = SQLGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id"), Column("name")],
            where_conditions=["age > 18"],
            joins=[],
            group_by=[],
            order_by=[("name", "asc")]
        )
        
        result = generator.generate(query_ir)
        
        # Check that result contains newlines for readability
        assert "\n" in result
        lines = result.split("\n")
        assert len(lines) >= 3  # At least SELECT, FROM, WHERE, ORDER BY
