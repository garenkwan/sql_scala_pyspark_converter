"""
Tests for PySpark generator.

This module tests the PySparkGenerator class including:
- Generating .select() methods
- Generating .filter() methods with PySpark syntax
- Generating .join() methods
- Generating .groupBy() methods
- Generating .orderBy() methods
- Table name mapping from SQL to PySpark
"""

import pytest
import tempfile
import os

from sql_scala_pyspark_converter.generators.pyspark_generator import PySparkGenerator
from sql_scala_pyspark_converter.models import Column, Table, JoinClause, QueryIR
from sql_scala_pyspark_converter.config import TableMappings


class TestSelectMethods:
    """Test generating .select() methods."""

    def test_generate_simple_select(self):
        """Test generating simple .select() method."""
        generator = PySparkGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id"), Column("name")],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "users" in result
        assert 'select(col("id"), col("name"))' in result

    def test_generate_select_with_column_aliases(self):
        """Test generating .select() with column aliases."""
        generator = PySparkGenerator()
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
        
        assert 'select(col("id").alias("user_id"), col("name").alias("full_name"))' in result

    def test_generate_select_with_expressions(self):
        """Test generating .select() with column expressions."""
        generator = PySparkGenerator()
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
        
        assert 'select(col("customer_id"), SUM(amount))' in result

    def test_generate_select_with_expression_and_alias(self):
        """Test generating .select() with expression and alias."""
        generator = PySparkGenerator()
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
        
        assert 'COUNT(*).alias("order_count")' in result


class TestFilterMethods:
    """Test generating .filter() methods with PySpark syntax."""

    def test_generate_filter_with_single_condition(self):
        """Test generating .filter() with single condition."""
        generator = PySparkGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id")],
            where_conditions=["age > 18"],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "filter" in result
        assert "col(" in result  # PySpark column syntax
        assert "age" in result
        assert "> 18" in result

    def test_generate_filter_with_equality_operator(self):
        """Test generating .filter() with == operator."""
        generator = PySparkGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id")],
            where_conditions=["status = 'active'"],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "filter" in result
        assert "==" in result
        assert "active" in result

    def test_generate_filter_with_multiple_conditions(self):
        """Test generating .filter() with multiple conditions joined by &."""
        generator = PySparkGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id")],
            where_conditions=["age > 18", "status = 'active'"],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "filter" in result
        assert "&" in result

    def test_generate_filter_with_inequality_operator(self):
        """Test generating .filter() with != operator."""
        generator = PySparkGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id")],
            where_conditions=["status != 'deleted'"],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "filter" in result
        assert "!=" in result


class TestJoinMethods:
    """Test generating .join() methods."""

    def test_generate_inner_join(self):
        """Test generating .join() with inner join type."""
        generator = PySparkGenerator()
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
        
        assert "join" in result
        assert "orders" in result
        assert "inner" in result

    def test_generate_left_join(self):
        """Test generating .join() with left join type."""
        generator = PySparkGenerator()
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
        
        assert "join" in result
        assert "left" in result

    def test_generate_right_join(self):
        """Test generating .join() with right join type."""
        generator = PySparkGenerator()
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
        
        assert "join" in result
        assert "right" in result

    def test_generate_full_join(self):
        """Test generating .join() with full outer join type."""
        generator = PySparkGenerator()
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
        
        assert "join" in result
        assert "outer" in result

    def test_generate_multiple_joins(self):
        """Test generating multiple .join() methods."""
        generator = PySparkGenerator()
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
        
        assert result.count("join") >= 2

    def test_generate_join_with_pyspark_condition_syntax(self):
        """Test that join conditions use PySpark == syntax."""
        generator = PySparkGenerator()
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
        
        assert "==" in result


class TestGroupByMethods:
    """Test generating .groupBy() methods."""

    def test_generate_group_by_single_column(self):
        """Test generating .groupBy() with single column."""
        generator = PySparkGenerator()
        query_ir = QueryIR(
            tables=[Table("products")],
            columns=[Column("category"), Column("count", expression="COUNT(*)")],
            where_conditions=[],
            joins=[],
            group_by=["category"],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "groupBy" in result
        assert 'groupBy(col("category"))' in result

    def test_generate_group_by_multiple_columns(self):
        """Test generating .groupBy() with multiple columns."""
        generator = PySparkGenerator()
        query_ir = QueryIR(
            tables=[Table("products")],
            columns=[Column("category"), Column("brand")],
            where_conditions=[],
            joins=[],
            group_by=["category", "brand"],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "groupBy" in result
        assert 'groupBy(col("category"), col("brand"))' in result

    def test_generate_group_by_with_aggregation(self):
        """Test generating .groupBy() with .agg() for aggregations."""
        generator = PySparkGenerator()
        query_ir = QueryIR(
            tables=[Table("orders")],
            columns=[
                Column("customer_id"),
                Column("total", expression="SUM(amount)", alias="total_amount")
            ],
            where_conditions=[],
            joins=[],
            group_by=["customer_id"],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "groupBy" in result
        assert "agg" in result
        assert "sum" in result.lower()

    def test_generate_group_by_with_count_aggregation(self):
        """Test generating .groupBy() with COUNT aggregation."""
        generator = PySparkGenerator()
        query_ir = QueryIR(
            tables=[Table("orders")],
            columns=[
                Column("customer_id"),
                Column("count", expression="COUNT(*)", alias="order_count")
            ],
            where_conditions=[],
            joins=[],
            group_by=["customer_id"],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "groupBy" in result
        assert "agg" in result
        assert "count" in result.lower()


class TestOrderByMethods:
    """Test generating .orderBy() methods."""

    def test_generate_order_by_single_column_asc(self):
        """Test generating .orderBy() with single column ascending."""
        generator = PySparkGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[("name", "asc")]
        )
        
        result = generator.generate(query_ir)
        
        assert "orderBy" in result
        assert 'orderBy(col("name").asc())' in result

    def test_generate_order_by_single_column_desc(self):
        """Test generating .orderBy() with single column descending."""
        generator = PySparkGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[("created_at", "desc")]
        )
        
        result = generator.generate(query_ir)
        
        assert "orderBy" in result
        assert 'orderBy(col("created_at").desc())' in result

    def test_generate_order_by_multiple_columns(self):
        """Test generating .orderBy() with multiple columns."""
        generator = PySparkGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[("last_name", "asc"), ("first_name", "desc")]
        )
        
        result = generator.generate(query_ir)
        
        assert "orderBy" in result
        assert 'orderBy(col("last_name").asc(), col("first_name").desc())' in result


class TestTableNameMapping:
    """Test table name mapping from SQL to PySpark."""

    def test_generate_with_table_mappings(self):
        """Test generating PySpark with table name mappings."""
        # Create temporary YAML file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings:\n')
            f.write('  customers: "customer_df"\n')
            f.write('  orders: "order_df"\n')
            temp_path = f.name
        
        try:
            mappings = TableMappings(temp_path)
            generator = PySparkGenerator(mappings)
            
            query_ir = QueryIR(
                tables=[Table("customers")],
                columns=[Column("id")],
                where_conditions=[],
                joins=[],
                group_by=[],
                order_by=[]
            )
            
            result = generator.generate(query_ir)
            
            assert "customer_df" in result
        finally:
            os.unlink(temp_path)

    def test_generate_with_join_table_mappings(self):
        """Test generating PySpark with table mappings in .join() methods."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings:\n')
            f.write('  customers: "customer_df"\n')
            f.write('  orders: "order_df"\n')
            temp_path = f.name
        
        try:
            mappings = TableMappings(temp_path)
            generator = PySparkGenerator(mappings)
            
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
            
            assert "customer_df" in result
            assert "order_df" in result
        finally:
            os.unlink(temp_path)

    def test_generate_without_mappings_uses_table_name_as_is(self):
        """Test that without mappings, table names are used as-is."""
        generator = PySparkGenerator()
        
        query_ir = QueryIR(
            tables=[Table("customers")],
            columns=[Column("id")],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        result = generator.generate(query_ir)
        
        assert "customers" in result

    def test_generate_with_unmapped_table_uses_name_as_is(self):
        """Test that unmapped tables use their name as-is."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('version: "1.0"\n')
            f.write('mappings:\n')
            f.write('  customers: "customer_df"\n')
            temp_path = f.name
        
        try:
            mappings = TableMappings(temp_path)
            generator = PySparkGenerator(mappings)
            
            query_ir = QueryIR(
                tables=[Table("unknown_table")],
                columns=[Column("id")],
                where_conditions=[],
                joins=[],
                group_by=[],
                order_by=[]
            )
            
            result = generator.generate(query_ir)
            
            assert "unknown_table" in result
        finally:
            os.unlink(temp_path)


class TestLimitMethod:
    """Test generating .limit() method."""

    def test_generate_limit(self):
        """Test generating .limit() method."""
        generator = PySparkGenerator()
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
        
        assert "limit(10)" in result

    def test_generate_no_limit_when_none(self):
        """Test that no .limit() method is generated when None."""
        generator = PySparkGenerator()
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
        
        assert "limit" not in result


class TestComplexQueries:
    """Test generating complex queries with multiple method chains."""

    def test_generate_query_with_all_methods(self):
        """Test generating query with all method chains."""
        generator = PySparkGenerator()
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
        
        assert "customers" in result
        assert "join" in result
        assert "select" in result
        assert "filter" in result
        assert "groupBy" in result
        assert "orderBy" in result
        assert "limit(100)" in result

    def test_generate_query_with_multiple_joins_and_conditions(self):
        """Test generating query with multiple joins and conditions."""
        generator = PySparkGenerator()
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
        
        assert result.count("join") >= 2
        assert "filter" in result
        assert "&" in result
        assert "orderBy" in result
        assert "limit(50)" in result

    def test_generate_formatted_method_chain(self):
        """Test that generated PySpark uses method chaining format."""
        generator = PySparkGenerator()
        query_ir = QueryIR(
            tables=[Table("users")],
            columns=[Column("id"), Column("name")],
            where_conditions=["age > 18"],
            joins=[],
            group_by=[],
            order_by=[("name", "asc")]
        )
        
        result = generator.generate(query_ir)
        
        # Check that result uses method chaining with dots
        assert "." in result
        # Check for newlines in method chain formatting
        assert "\n" in result


class TestErrorHandling:
    """Test error handling in PySpark generator."""

    def test_generate_raises_error_for_empty_tables(self):
        """Test that generator raises error when no tables provided."""
        generator = PySparkGenerator()
        query_ir = QueryIR(
            tables=[],
            columns=[Column("id")],
            where_conditions=[],
            joins=[],
            group_by=[],
            order_by=[]
        )
        
        with pytest.raises(ValueError):
            generator.generate(query_ir)
