"""
Scala Spark query generator from intermediate representation.

This module generates Scala Spark DataFrame code from the QueryIR intermediate representation,
converting SQL or PySpark operations to Scala DataFrame method chains.
"""

from typing import List, Optional
from ..models import QueryIR, Column, Table, JoinClause
from ..config import TableMappings


class ScalaGenerator:
    """
    Generates Scala Spark DataFrame code from intermediate representation.
    
    This class takes a QueryIR object and produces Scala DataFrame method chain code,
    using table mappings to convert SQL table names to DataFrame variable references.
    
    Attributes:
        mappings: TableMappings instance for converting SQL tables to DataFrame references
    
    Example:
        >>> mappings = TableMappings("table_mappings.yaml")
        >>> generator = ScalaGenerator(mappings)
        >>> scala = generator.generate(query_ir)
        'customerDF.select($"customer_id", $"name").filter($"status" === "active")'
    """
    
    def __init__(self, mappings: Optional[TableMappings] = None):
        """
        Initialize the Scala generator.
        
        Args:
            mappings: Optional TableMappings instance for table name conversion.
                     If None, table names are used as-is.
        """
        self.mappings = mappings
    
    def generate(self, query_ir: QueryIR) -> str:
        """
        Generate Scala DataFrame code from intermediate representation.
        
        Args:
            query_ir: QueryIR object containing the query structure
            
        Returns:
            Scala DataFrame method chain string
            
        Example:
            >>> scala = generator.generate(query_ir)
            'df.select($"id", $"name").filter($"active" === true)'
        """
        if not query_ir.tables:
            raise ValueError("QueryIR must have at least one table")
        
        # Start with the base DataFrame reference
        base_table = query_ir.tables[0]
        df_ref = self._resolve_dataframe_ref(base_table.name)
        
        # Build method chain
        parts = [df_ref]
        
        # Add joins first (they come before select in Scala)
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
        return ".\n  ".join(parts)
    
    def _generate_select(self, columns: List[Column]) -> str:
        """
        Generate .select() method with Scala column syntax ($"column").
        
        Args:
            columns: List of Column objects
            
        Returns:
            select() method call string
            
        Example:
            >>> _generate_select([Column("id"), Column("name", alias="customer_name")])
            'select($"id", $"name".as("customer_name"))'
        """
        column_parts = []
        
        for col in columns:
            if col.expression:
                # Use expression directly for aggregations
                col_str = col.expression
            else:
                # Use Scala column syntax
                col_str = f'$"{col.name}"'
            
            # Add alias if present
            if col.alias:
                col_str = f'{col_str}.as("{col.alias}")'
            
            column_parts.append(col_str)
        
        return f'select({", ".join(column_parts)})'
    
    def _generate_filter(self, conditions: List[str]) -> str:
        """
        Generate .filter() method with Scala conditions (===, &&, ||).
        
        Args:
            conditions: List of condition strings
            
        Returns:
            filter() method call string
            
        Example:
            >>> _generate_filter(["status = 'active'", "age > 18"])
            'filter($"status" === "active" && $"age" > 18)'
        """
        # Convert SQL conditions to Scala syntax
        scala_conditions = []
        for cond in conditions:
            scala_cond = self._convert_condition_to_scala(cond)
            scala_conditions.append(scala_cond)
        
        # Combine with &&
        combined = " && ".join(f"({cond})" for cond in scala_conditions)
        return f"filter({combined})"
    
    def _generate_joins(self, joins: List[JoinClause]) -> str:
        """
        Generate .join() method with join types and conditions.
        
        Args:
            joins: List of JoinClause objects
            
        Returns:
            join() method calls string
            
        Example:
            >>> _generate_joins([JoinClause("inner", Table("orderDF"), "c.id = o.customer_id")])
            'join(orderDF, $"c.id" === $"o.customer_id", "inner")'
        """
        join_parts = []
        
        for join in joins:
            df_ref = self._resolve_dataframe_ref(join.table.name)
            
            # Convert condition to Scala syntax
            scala_condition = self._convert_condition_to_scala(join.condition)
            
            # Map join type
            join_type = join.join_type.lower()
            if join_type in ["left_outer", "left"]:
                join_type = "left"
            elif join_type in ["right_outer", "right"]:
                join_type = "right"
            elif join_type in ["full_outer", "full"]:
                join_type = "outer"
            
            join_parts.append(f'join({df_ref}, {scala_condition}, "{join_type}")')
        
        return ".\n  ".join(join_parts)
    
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
            'groupBy($"customer_id").agg(count("*").as("count"))'
        """
        # Generate groupBy columns
        group_cols = [f'$"{col}"' for col in group_by_columns]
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
                agg_expr = self._convert_aggregation_to_scala(col.expression)
                if col.alias:
                    agg_expr = f'{agg_expr}.as("{col.alias}")'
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
            'orderBy($"name".asc, $"age".desc)'
        """
        order_parts = []
        
        for column, direction in order_by_columns:
            col_ref = f'$"{column}"'
            direction_method = "desc" if direction.lower() == "desc" else "asc"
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
            'customerDF'
        """
        if self.mappings:
            try:
                return self.mappings.get_scala_table(table_ref)
            except Exception:
                # If mapping fails, use the name as-is
                return table_ref
        return table_ref
    
    def _convert_condition_to_scala(self, condition: str) -> str:
        """
        Convert SQL condition to Scala DataFrame syntax.
        
        Converts:
        - = to ===
        - != or <> to =!=
        - AND to &&
        - OR to ||
        - Column references to $"column" syntax
        
        Args:
            condition: SQL condition string
            
        Returns:
            Scala condition string
            
        Example:
            >>> _convert_condition_to_scala("status = 'active'")
            '$"status" === "active"'
        """
        import re
        
        # Replace operators
        scala_cond = condition
        
        # Replace logical operators
        scala_cond = scala_cond.replace(" AND ", " && ")
        scala_cond = scala_cond.replace(" and ", " && ")
        scala_cond = scala_cond.replace(" OR ", " || ")
        scala_cond = scala_cond.replace(" or ", " || ")
        
        # Replace comparison operators - order matters!
        # First handle != and <> before handling =
        scala_cond = re.sub(r'\s*!=\s*', ' =!= ', scala_cond)
        scala_cond = re.sub(r'\s*<>\s*', ' =!= ', scala_cond)
        
        # Now replace = with === (but not in <=, >=, or already converted =!=)
        # Use negative lookbehind and lookahead to avoid matching these cases
        scala_cond = re.sub(r'(?<![!<>])\s*=\s*(?![=>!])', ' === ', scala_cond)
        
        # Convert column references to $"column" syntax
        # This is a simplified approach - matches word characters before operators
        scala_cond = re.sub(r'\b([a-zA-Z_][a-zA-Z0-9_]*\.[a-zA-Z_][a-zA-Z0-9_]*)\b', r'$"\1"', scala_cond)
        scala_cond = re.sub(r'\b([a-zA-Z_][a-zA-Z0-9_]*)\b(?=\s*(?:===|=!=|>|<|>=|<=))', r'$"\1"', scala_cond)
        
        return scala_cond
    
    def _convert_aggregation_to_scala(self, expression: str) -> str:
        """
        Convert SQL aggregation to Scala aggregation function.
        
        Args:
            expression: SQL aggregation expression (e.g., "COUNT(*)", "SUM(amount)")
            
        Returns:
            Scala aggregation expression
            
        Example:
            >>> _convert_aggregation_to_scala("COUNT(*)")
            'count("*")'
            >>> _convert_aggregation_to_scala("SUM(amount)")
            'sum($"amount")'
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
                return f'{func_name}($"{arg}")'
        
        return expression
