"""
PySpark query generator from intermediate representation.

This module generates PySpark DataFrame code from the QueryIR intermediate representation,
converting SQL or Scala operations to PySpark DataFrame method chains.
"""

from typing import List, Optional
from ..models import QueryIR, Column, Table, JoinClause
from ..config import TableMappings


class PySparkGenerator:
    """
    Generates PySpark DataFrame code from intermediate representation.
    
    This class takes a QueryIR object and produces PySpark DataFrame method chain code,
    using table mappings to convert SQL table names to DataFrame variable references.
    
    Attributes:
        mappings: TableMappings instance for converting SQL tables to DataFrame references
    
    Example:
        >>> mappings = TableMappings("table_mappings.yaml")
        >>> generator = PySparkGenerator(mappings)
        >>> pyspark = generator.generate(query_ir)
        'customer_df.select(col("customer_id"), col("name")).filter(col("status") == "active")'
    """
    
    def __init__(self, mappings: Optional[TableMappings] = None):
        """
        Initialize the PySpark generator.
        
        Args:
            mappings: Optional TableMappings instance for table name conversion.
                     If None, table names are used as-is.
        """
        self.mappings = mappings
    
    def generate(self, query_ir: QueryIR) -> str:
        """
        Generate PySpark DataFrame code from intermediate representation.
        
        Args:
            query_ir: QueryIR object containing the query structure
            
        Returns:
            PySpark DataFrame method chain string
            
        Example:
            >>> pyspark = generator.generate(query_ir)
            'df.select(col("id"), col("name")).filter(col("active") == True)'
        """
        if not query_ir.tables:
            raise ValueError("QueryIR must have at least one table")
        
        # Start with the base DataFrame reference
        base_table = query_ir.tables[0]
        df_ref = self._resolve_dataframe_ref(base_table.name)
        
        # Build method chain
        parts = [df_ref]
        
        # Add joins first (they come before select in PySpark)
        if query_ir.joins:
            join_code = self._generate_joins(query_ir.joins)
            parts.append(join_code)
        
        # Add select
        if query_ir.columns:
            select_code = self._generate_select(query_ir.columns)
            parts.append(select_code)
        
        # Add filter (WHERE)
        if query_ir.where_conditions:
            filter_code = self._generate_filter(query_ir.where_conditions)
            parts.append(filter_code)
        
        # Add groupBy
        if query_ir.group_by:
            group_by_code = self._generate_group_by(query_ir.group_by, query_ir.columns)
            parts.append(group_by_code)
        
        # Add orderBy
        if query_ir.order_by:
            order_by_code = self._generate_order_by(query_ir.order_by)
            parts.append(order_by_code)
        
        # Add limit
        if query_ir.limit is not None:
            limit_code = self._generate_limit(query_ir.limit)
            parts.append(limit_code)
        
        # Join all parts with method chaining
        return ".\\\n  ".join(parts)
    
    def _generate_select(self, columns: List[Column]) -> str:
        """
        Generate .select() method with PySpark column syntax (col("column")).
        
        Args:
            columns: List of Column objects
            
        Returns:
            select() method call string
            
        Example:
            >>> _generate_select([Column("id"), Column("name", alias="customer_name")])
            'select(col("id"), col("name").alias("customer_name"))'
        """
        column_parts = []
        
        for col in columns:
            if col.expression:
                # Use expression directly for aggregations
                col_str = col.expression
            else:
                # Use PySpark column syntax
                col_str = f'col("{col.name}")'
            
            # Add alias if present
            if col.alias:
                col_str = f'{col_str}.alias("{col.alias}")'
            
            column_parts.append(col_str)
        
        return f'select({", ".join(column_parts)})'
    
    def _generate_filter(self, conditions: List[str]) -> str:
        """
        Generate .filter() method with PySpark conditions (==, &, |).
        
        Args:
            conditions: List of condition strings
            
        Returns:
            filter() method call string
            
        Example:
            >>> _generate_filter(["status = 'active'", "age > 18"])
            'filter((col("status") == "active") & (col("age") > 18))'
        """
        # Convert SQL conditions to PySpark syntax
        pyspark_conditions = []
        for cond in conditions:
            pyspark_cond = self._convert_condition_to_pyspark(cond)
            pyspark_conditions.append(pyspark_cond)
        
        # Combine with &
        combined = " & ".join(f"({cond})" for cond in pyspark_conditions)
        return f"filter({combined})"
    
    def _generate_joins(self, joins: List[JoinClause]) -> str:
        """
        Generate .join() method with join types and conditions.
        
        Args:
            joins: List of JoinClause objects
            
        Returns:
            join() method calls string
            
        Example:
            >>> _generate_joins([JoinClause("inner", Table("order_df"), "c.id = o.customer_id")])
            'join(order_df, col("c.id") == col("o.customer_id"), "inner")'
        """
        join_parts = []
        
        for join in joins:
            df_ref = self._resolve_dataframe_ref(join.table.name)
            
            # Convert condition to PySpark syntax
            pyspark_condition = self._convert_condition_to_pyspark(join.condition)
            
            # Map join type
            join_type = join.join_type.lower()
            if join_type in ["left_outer", "left"]:
                join_type = "left"
            elif join_type in ["right_outer", "right"]:
                join_type = "right"
            elif join_type in ["full_outer", "full"]:
                join_type = "outer"
            
            join_parts.append(f'join({df_ref}, {pyspark_condition}, "{join_type}")')
        
        return ".\\\n  ".join(join_parts)
    
    def _generate_group_by(self, group_by_columns: List[str], columns: List[Column]) -> str:
        """
        Generate .groupBy() and aggregation methods.
        
        Args:
            group_by_columns: List of column names to group by
            columns: List of Column objects (to extract aggregations)
            
        Returns:
            groupBy() method call with aggregations
            
        Example:
            >>> _generate_group_by(["customer_id"], [Column("COUNT(*)", alias="count")])
            'groupBy(col("customer_id")).agg(count("*").alias("count"))'
        """
        # Generate groupBy columns
        group_cols = [f'col("{col}")' for col in group_by_columns]
        group_by_str = f'groupBy({", ".join(group_cols)})'
        
        # Extract aggregation columns
        agg_columns = [col for col in columns if col.expression and any(
            agg in col.expression.upper() 
            for agg in ["COUNT", "SUM", "AVG", "MAX", "MIN"]
        )]
        
        if agg_columns:
            # Generate aggregation expressions
            agg_parts = []
            for col in agg_columns:
                agg_expr = self._convert_aggregation_to_pyspark(col.expression)
                if col.alias:
                    agg_expr = f'{agg_expr}.alias("{col.alias}")'
                agg_parts.append(agg_expr)
            
            return f'{group_by_str}.agg({", ".join(agg_parts)})'
        
        return group_by_str
    
    def _generate_order_by(self, order_by_columns: List[tuple]) -> str:
        """
        Generate .orderBy() method with asc/desc.
        
        Args:
            order_by_columns: List of tuples (column, direction)
            
        Returns:
            orderBy() method call string
            
        Example:
            >>> _generate_order_by([("name", "asc"), ("age", "desc")])
            'orderBy(col("name").asc(), col("age").desc())'
        """
        order_parts = []
        
        for column, direction in order_by_columns:
            col_ref = f'col("{column}")'
            direction_method = "desc()" if direction.lower() == "desc" else "asc()"
            order_parts.append(f"{col_ref}.{direction_method}")
        
        return f'orderBy({", ".join(order_parts)})'
    
    def _generate_limit(self, limit: int) -> str:
        """
        Generate .limit() method.
        
        Args:
            limit: Number of rows to limit
            
        Returns:
            limit() method call string
            
        Example:
            >>> _generate_limit(10)
            'limit(10)'
        """
        return f"limit({limit})"
    
    def _resolve_dataframe_ref(self, table_ref: str) -> str:
        """
        Resolve DataFrame reference using table mappings.
        
        If mappings are provided, converts SQL table names to DataFrame references.
        Otherwise, returns the table reference as-is.
        
        Args:
            table_ref: Table or DataFrame reference name
            
        Returns:
            DataFrame variable name
            
        Example:
            >>> _resolve_dataframe_ref("customers")
            'customer_df'
        """
        if self.mappings:
            try:
                return self.mappings.get_scala_table(table_ref)
            except Exception:
                # If mapping fails, use the name as-is
                return table_ref
        return table_ref
    
    def _convert_condition_to_pyspark(self, condition: str) -> str:
        """
        Convert SQL condition to PySpark DataFrame syntax.
        
        Converts:
        - = to ==
        - <> to !=
        - AND to &
        - OR to |
        - Column references to col("column") syntax
        
        Args:
            condition: SQL condition string
            
        Returns:
            PySpark condition string
            
        Example:
            >>> _convert_condition_to_pyspark("status = 'active'")
            'col("status") == "active"'
        """
        # Replace operators
        pyspark_cond = condition
        
        # Replace logical operators
        pyspark_cond = pyspark_cond.replace(" AND ", " & ")
        pyspark_cond = pyspark_cond.replace(" and ", " & ")
        pyspark_cond = pyspark_cond.replace(" OR ", " | ")
        pyspark_cond = pyspark_cond.replace(" or ", " | ")
        
        # Replace comparison operators
        pyspark_cond = pyspark_cond.replace(" <> ", " != ")
        
        # Replace = with == (but not in ==, !=, <=, >=)
        import re
        pyspark_cond = re.sub(r'(?<![=!<>])\s*=\s*(?!=)', ' == ', pyspark_cond)
        
        # Convert column references to col("column") syntax
        # This is a simplified approach - matches word characters before operators
        pyspark_cond = re.sub(r'\b([a-zA-Z_][a-zA-Z0-9_]*\.[a-zA-Z_][a-zA-Z0-9_]*)\b', r'col("\1")', pyspark_cond)
        pyspark_cond = re.sub(r'\b([a-zA-Z_][a-zA-Z0-9_]*)\b(?=\s*(?:==|!=|>|<|>=|<=))', r'col("\1")', pyspark_cond)
        
        return pyspark_cond
    
    def _convert_aggregation_to_pyspark(self, expression: str) -> str:
        """
        Convert SQL aggregation to PySpark aggregation function.
        
        Args:
            expression: SQL aggregation expression (e.g., "COUNT(*)", "SUM(amount)")
            
        Returns:
            PySpark aggregation expression
            
        Example:
            >>> _convert_aggregation_to_pyspark("COUNT(*)")
            'count("*")'
            >>> _convert_aggregation_to_pyspark("SUM(amount)")
            'sum(col("amount"))'
        """
        import re
        
        # Match aggregation pattern: FUNCTION(column)
        match = re.match(r'(\w+)\s*\(\s*([^)]+)\s*\)', expression, re.IGNORECASE)
        if match:
            func_name = match.group(1).lower()
            arg = match.group(2).strip()
            
            # Handle special case for *
            if arg == "*":
                return f'{func_name}("*")'
            else:
                # Convert column reference
                return f'{func_name}(col("{arg}"))'
        
        return expression
