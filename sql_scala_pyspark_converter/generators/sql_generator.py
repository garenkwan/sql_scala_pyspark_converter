"""
SQL query generator from intermediate representation.

This module generates SQL queries from the QueryIR intermediate representation,
converting Scala/PySpark DataFrame operations back to SQL syntax.
"""

from typing import List, Optional
from ..models import QueryIR, Column, Table, JoinClause
from ..config import TableMappings


class SQLGenerator:
    """
    Generates SQL queries from intermediate representation.
    
    This class takes a QueryIR object and produces a formatted SQL query string,
    using table mappings to convert DataFrame references back to SQL table names.
    
    Attributes:
        mappings: TableMappings instance for converting DataFrame references to SQL tables
    
    Example:
        >>> mappings = TableMappings("table_mappings.yaml")
        >>> generator = SQLGenerator(mappings)
        >>> sql = generator.generate(query_ir)
        'SELECT customer_id, name FROM customers WHERE status = 'active''
    """
    
    def __init__(self, mappings: Optional[TableMappings] = None):
        """
        Initialize the SQL generator.
        
        Args:
            mappings: Optional TableMappings instance for table name conversion.
                     If None, table names are used as-is.
        """
        self.mappings = mappings
    
    def generate(self, query_ir: QueryIR) -> str:
        """
        Generate SQL query from intermediate representation.
        
        Args:
            query_ir: QueryIR object containing the query structure
            
        Returns:
            Formatted SQL query string
            
        Example:
            >>> sql = generator.generate(query_ir)
            'SELECT id, name FROM customers WHERE active = true'
        """
        parts = []
        
        # Generate SELECT clause
        select_clause = self._generate_select(query_ir.columns)
        parts.append(select_clause)
        
        # Generate FROM clause
        from_clause = self._generate_from(query_ir.tables)
        parts.append(from_clause)
        
        # Generate JOIN clauses
        if query_ir.joins:
            join_clauses = self._generate_joins(query_ir.joins)
            parts.append(join_clauses)
        
        # Generate WHERE clause
        if query_ir.where_conditions:
            where_clause = self._generate_where(query_ir.where_conditions)
            parts.append(where_clause)
        
        # Generate GROUP BY clause
        if query_ir.group_by:
            group_by_clause = self._generate_group_by(query_ir.group_by)
            parts.append(group_by_clause)
        
        # Generate ORDER BY clause
        if query_ir.order_by:
            order_by_clause = self._generate_order_by(query_ir.order_by)
            parts.append(order_by_clause)
        
        # Generate LIMIT clause
        if query_ir.limit is not None:
            limit_clause = self._generate_limit(query_ir.limit)
            parts.append(limit_clause)
        
        # Join all parts with newlines for readability
        return "\n".join(parts)
    
    def _generate_select(self, columns: List[Column]) -> str:
        """
        Generate SELECT clause from Column objects.
        
        Args:
            columns: List of Column objects
            
        Returns:
            SELECT clause string
            
        Example:
            >>> _generate_select([Column("id"), Column("name", alias="customer_name")])
            'SELECT id, name AS customer_name'
        """
        if not columns:
            return "SELECT *"
        
        column_parts = []
        for col in columns:
            if col.expression:
                # Use the expression if provided (e.g., aggregations)
                col_str = col.expression
            else:
                col_str = col.name
            
            # Add alias if present
            if col.alias:
                col_str = f"{col_str} AS {col.alias}"
            
            column_parts.append(col_str)
        
        return f"SELECT {', '.join(column_parts)}"
    
    def _generate_from(self, tables: List[Table]) -> str:
        """
        Generate FROM clause from Table objects using reverse table mappings.
        
        Args:
            tables: List of Table objects
            
        Returns:
            FROM clause string
            
        Example:
            >>> _generate_from([Table("customerDF", alias="c")])
            'FROM customers AS c'
        """
        if not tables:
            return ""
        
        # Use the first table as the main FROM table
        main_table = tables[0]
        table_name = self._resolve_table_name(main_table.name)
        
        from_clause = f"FROM {table_name}"
        
        # Add alias if present
        if main_table.alias:
            from_clause += f" AS {main_table.alias}"
        
        return from_clause
    
    def _generate_joins(self, joins: List[JoinClause]) -> str:
        """
        Generate JOIN clauses from JoinClause objects.
        
        Args:
            joins: List of JoinClause objects
            
        Returns:
            JOIN clauses string
            
        Example:
            >>> _generate_joins([JoinClause("inner", Table("orderDF"), "c.id = o.customer_id")])
            'INNER JOIN orders ON c.id = o.customer_id'
        """
        join_parts = []
        
        for join in joins:
            # Map join type to SQL syntax
            join_type_map = {
                "inner": "INNER JOIN",
                "left": "LEFT JOIN",
                "right": "RIGHT JOIN",
                "full": "FULL OUTER JOIN",
                "left_outer": "LEFT JOIN",
                "right_outer": "RIGHT JOIN",
                "full_outer": "FULL OUTER JOIN"
            }
            
            join_type_sql = join_type_map.get(join.join_type.lower(), "INNER JOIN")
            table_name = self._resolve_table_name(join.table.name)
            
            join_clause = f"{join_type_sql} {table_name}"
            
            # Add alias if present
            if join.table.alias:
                join_clause += f" AS {join.table.alias}"
            
            # Add join condition
            join_clause += f" ON {join.condition}"
            
            join_parts.append(join_clause)
        
        return "\n".join(join_parts)
    
    def _generate_where(self, conditions: List[str]) -> str:
        """
        Generate WHERE clause from conditions.
        
        Args:
            conditions: List of condition strings
            
        Returns:
            WHERE clause string
            
        Example:
            >>> _generate_where(["status = 'active'", "age > 18"])
            "WHERE status = 'active' AND age > 18"
        """
        if not conditions:
            return ""
        
        # Join multiple conditions with AND
        combined_condition = " AND ".join(f"({cond})" for cond in conditions)
        return f"WHERE {combined_condition}"
    
    def _generate_group_by(self, group_by_columns: List[str]) -> str:
        """
        Generate GROUP BY clause.
        
        Args:
            group_by_columns: List of column names to group by
            
        Returns:
            GROUP BY clause string
            
        Example:
            >>> _generate_group_by(["customer_id", "region"])
            'GROUP BY customer_id, region'
        """
        if not group_by_columns:
            return ""
        
        return f"GROUP BY {', '.join(group_by_columns)}"
    
    def _generate_order_by(self, order_by_columns: List[tuple]) -> str:
        """
        Generate ORDER BY clause with ASC/DESC.
        
        Args:
            order_by_columns: List of tuples (column, direction)
            
        Returns:
            ORDER BY clause string
            
        Example:
            >>> _generate_order_by([("name", "asc"), ("age", "desc")])
            'ORDER BY name ASC, age DESC'
        """
        if not order_by_columns:
            return ""
        
        order_parts = []
        for column, direction in order_by_columns:
            # Normalize direction to uppercase
            direction_sql = direction.upper() if direction else "ASC"
            order_parts.append(f"{column} {direction_sql}")
        
        return f"ORDER BY {', '.join(order_parts)}"
    
    def _generate_limit(self, limit: int) -> str:
        """
        Generate LIMIT clause.
        
        Args:
            limit: Number of rows to limit
            
        Returns:
            LIMIT clause string
            
        Example:
            >>> _generate_limit(10)
            'LIMIT 10'
        """
        return f"LIMIT {limit}"
    
    def _resolve_table_name(self, table_ref: str) -> str:
        """
        Resolve table name using reverse mappings.
        
        If mappings are provided, converts DataFrame references back to SQL table names.
        Otherwise, returns the table reference as-is.
        
        Args:
            table_ref: Table or DataFrame reference name
            
        Returns:
            SQL table name
            
        Example:
            >>> _resolve_table_name("customerDF")
            'customers'
        """
        if self.mappings:
            try:
                return self.mappings.get_sql_table(table_ref)
            except Exception:
                # If mapping fails, use the name as-is
                return table_ref
        return table_ref
