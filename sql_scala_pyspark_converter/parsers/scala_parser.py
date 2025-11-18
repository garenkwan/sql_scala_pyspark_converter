"""
Scala Spark parser that converts Scala DataFrame operations to intermediate representation.

This module parses Scala Spark DataFrame method chains and extracts components like
select, filter, join, groupBy, and orderBy operations, converting them to the
common intermediate representation.
"""

import re
from typing import List, Tuple, Optional

from ..models import Column, Table, JoinClause, QueryIR
from ..exceptions import ParseError, UnsupportedOperationError


class ScalaParser:
    """
    Parser for Scala Spark DataFrame operations.
    
    This parser handles Scala DataFrame method chains including:
    - .select() with column references ($"column")
    - .filter() or .where() with conditions
    - .join() operations with join types
    - .groupBy() with aggregations
    - .orderBy() with asc/desc
    """
    
    def parse(self, query: str) -> QueryIR:
        """
        Parse a Scala Spark query and return its intermediate representation.
        
        Args:
            query: Scala Spark code string to parse
            
        Returns:
            QueryIR object representing the parsed query
            
        Raises:
            ParseError: If the query has invalid Scala syntax or cannot be parsed
            UnsupportedOperationError: If the query contains operations that cannot be converted
        """
        if not query or not query.strip():
            raise ParseError("Cannot parse empty query")
        
        try:
            # Clean up the query
            query = query.strip()
            
            # Extract the base DataFrame/table reference
            tables = self._extract_tables(query)
            
            # Extract columns from .select()
            columns = self._extract_columns(query)
            
            # Extract filter conditions from .filter() or .where()
            where_conditions = self._extract_where_conditions(query)
            
            # Extract joins
            joins = self._extract_joins(query)
            
            # Extract group by
            group_by = self._extract_group_by(query)
            
            # Extract order by
            order_by = self._extract_order_by(query)
            
            # Extract limit
            limit = self._extract_limit(query)
            
            return QueryIR(
                tables=tables,
                columns=columns,
                where_conditions=where_conditions,
                joins=joins,
                group_by=group_by,
                order_by=order_by,
                limit=limit
            )
            
        except (ParseError, UnsupportedOperationError):
            raise
        except Exception as e:
            raise ParseError(f"Failed to parse Scala query: {str(e)}")
    
    def _extract_tables(self, query: str) -> List[Table]:
        """Extract DataFrame references from the query."""
        tables = []
        
        # Look for DataFrame variable at the start or after val/var
        # Pattern: val/var name = ... or just dataframeName.select(...)
        
        # Try to find the base DataFrame reference
        # Pattern 1: variableName.method
        match = re.search(r'(\w+)\s*\.(?:select|filter|where|join|groupBy|orderBy|limit)', query)
        if match:
            df_name = match.group(1)
            # Skip common keywords
            if df_name not in ('val', 'var', 'def', 'class', 'object', 'trait'):
                tables.append(Table(name=df_name))
        
        # If no table found, try to extract from val/var declaration
        if not tables:
            match = re.search(r'(?:val|var)\s+(\w+)\s*=', query)
            if match:
                df_name = match.group(1)
                tables.append(Table(name=df_name))
        
        # If still no table found, raise error
        if not tables:
            raise ParseError("No DataFrame reference found in Scala query")
        
        return tables
    
    def _extract_columns(self, query: str) -> List[Column]:
        """Extract columns from .select() method."""
        columns = []
        
        # Pattern for .select(...) - handles both $"column" and col("column") syntax
        select_pattern = r'\.select\s*\((.*?)\)'
        
        # Find all select calls
        for match in re.finditer(select_pattern, query):
            select_content = match.group(1)
            
            # Extract individual columns
            # Handle $"column" syntax
            scala_col_pattern = r'\$"([^"]+)"'
            for col_match in re.finditer(scala_col_pattern, select_content):
                col_name = col_match.group(1)
                columns.append(Column(name=col_name))
            
            # Handle col("column") syntax
            col_func_pattern = r'col\s*\(\s*"([^"]+)"\s*\)'
            for col_match in re.finditer(col_func_pattern, select_content):
                col_name = col_match.group(1)
                # Avoid duplicates
                if not any(c.name == col_name for c in columns):
                    columns.append(Column(name=col_name))
            
            # Handle column aliases: $"column" as "alias" or .as("alias")
            alias_pattern = r'\$"([^"]+)"\s+as\s+"([^"]+)"'
            for alias_match in re.finditer(alias_pattern, select_content, re.IGNORECASE):
                col_name = alias_match.group(1)
                alias = alias_match.group(2)
                # Replace or add with alias
                columns = [c for c in columns if c.name != col_name]
                columns.append(Column(name=col_name, alias=alias))
            
            # Handle .as("alias") method
            as_method_pattern = r'\$"([^"]+)"\s*\.as\s*\(\s*"([^"]+)"\s*\)'
            for alias_match in re.finditer(as_method_pattern, select_content):
                col_name = alias_match.group(1)
                alias = alias_match.group(2)
                # Replace or add with alias
                columns = [c for c in columns if c.name != col_name]
                columns.append(Column(name=col_name, alias=alias))
        
        # If no columns found, return all columns (SELECT *)
        if not columns:
            columns.append(Column(name="*"))
        
        return columns
    
    def _extract_where_conditions(self, query: str) -> List[str]:
        """Extract filter/where conditions from the query."""
        conditions = []
        
        # Pattern for .filter(...) or .where(...)
        filter_pattern = r'\.(?:filter|where)\s*\((.*?)\)'
        
        for match in re.finditer(filter_pattern, query):
            condition = match.group(1).strip()
            
            # Convert Scala syntax to SQL-like syntax for IR
            # Replace === with =
            condition = re.sub(r'===', '=', condition)
            # Replace !== with !=
            condition = re.sub(r'!==', '!=', condition)
            # Replace && with AND
            condition = re.sub(r'&&', 'AND', condition)
            # Replace || with OR
            condition = re.sub(r'\|\|', 'OR', condition)
            # Replace $"column" with column
            condition = re.sub(r'\$"([^"]+)"', r'\1', condition)
            
            if condition:
                conditions.append(condition)
        
        return conditions
    
    def _extract_joins(self, query: str) -> List[JoinClause]:
        """Extract join operations from the query."""
        joins = []
        
        # Pattern for .join(df, condition, joinType) or .join(df, condition)
        # More flexible pattern to handle various join formats
        join_pattern = r'\.join\s*\(\s*(\w+)\s*(?:,\s*(.*?))?\s*(?:,\s*"(\w+)")?\s*\)'
        
        for match in re.finditer(join_pattern, query):
            table_name = match.group(1)
            condition = match.group(2) if match.group(2) else ""
            join_type = match.group(3) if match.group(3) else "inner"
            
            # Clean up condition
            if condition:
                # Convert Scala syntax to SQL-like syntax
                condition = re.sub(r'===', '=', condition)
                condition = re.sub(r'!==', '!=', condition)
                condition = re.sub(r'&&', 'AND', condition)
                condition = re.sub(r'\|\|', 'OR', condition)
                condition = re.sub(r'\$"([^"]+)"', r'\1', condition)
                condition = condition.strip()
            
            # Normalize join type
            join_type = join_type.lower()
            if join_type not in ('inner', 'left', 'right', 'full', 'left_outer', 'right_outer', 'full_outer'):
                join_type = 'inner'
            
            # Convert outer join types to standard names
            if join_type == 'left_outer':
                join_type = 'left'
            elif join_type == 'right_outer':
                join_type = 'right'
            elif join_type == 'full_outer':
                join_type = 'full'
            
            joins.append(JoinClause(
                join_type=join_type,
                table=Table(name=table_name),
                condition=condition
            ))
        
        return joins
    
    def _extract_group_by(self, query: str) -> List[str]:
        """Extract groupBy columns from the query."""
        group_by = []
        
        # Pattern for .groupBy(...)
        groupby_pattern = r'\.groupBy\s*\((.*?)\)'
        
        match = re.search(groupby_pattern, query)
        if match:
            groupby_content = match.group(1)
            
            # Extract column names from $"column" syntax
            scala_col_pattern = r'\$"([^"]+)"'
            for col_match in re.finditer(scala_col_pattern, groupby_content):
                col_name = col_match.group(1)
                group_by.append(col_name)
            
            # Extract from col("column") syntax
            col_func_pattern = r'col\s*\(\s*"([^"]+)"\s*\)'
            for col_match in re.finditer(col_func_pattern, groupby_content):
                col_name = col_match.group(1)
                if col_name not in group_by:
                    group_by.append(col_name)
            
            # Extract simple column names (without quotes)
            if not group_by:
                simple_cols = re.findall(r'\b(\w+)\b', groupby_content)
                for col in simple_cols:
                    if col not in ('col', 'groupBy') and col not in group_by:
                        group_by.append(col)
        
        return group_by
    
    def _extract_order_by(self, query: str) -> List[Tuple[str, str]]:
        """Extract orderBy columns with direction from the query."""
        order_by = []
        
        # Pattern for .orderBy(...) or .sort(...)
        orderby_pattern = r'\.(?:orderBy|sort)\s*\((.*?)\)'
        
        match = re.search(orderby_pattern, query)
        if match:
            orderby_content = match.group(1)
            
            # Look for .asc or .desc methods
            # Pattern: $"column".asc or $"column".desc
            asc_desc_pattern = r'\$"([^"]+)"\s*\.\s*(asc|desc)'
            for col_match in re.finditer(asc_desc_pattern, orderby_content):
                col_name = col_match.group(1)
                direction = col_match.group(2).lower()
                order_by.append((col_name, direction))
            
            # Pattern: col("column").asc or col("column").desc
            col_asc_desc_pattern = r'col\s*\(\s*"([^"]+)"\s*\)\s*\.\s*(asc|desc)'
            for col_match in re.finditer(col_asc_desc_pattern, orderby_content):
                col_name = col_match.group(1)
                direction = col_match.group(2).lower()
                if not any(col == col_name for col, _ in order_by):
                    order_by.append((col_name, direction))
            
            # If no explicit asc/desc, look for plain column references (default to asc)
            if not order_by:
                scala_col_pattern = r'\$"([^"]+)"'
                for col_match in re.finditer(scala_col_pattern, orderby_content):
                    col_name = col_match.group(1)
                    order_by.append((col_name, 'asc'))
                
                # Also check col() syntax
                col_func_pattern = r'col\s*\(\s*"([^"]+)"\s*\)'
                for col_match in re.finditer(col_func_pattern, orderby_content):
                    col_name = col_match.group(1)
                    if not any(col == col_name for col, _ in order_by):
                        order_by.append((col_name, 'asc'))
        
        return order_by
    
    def _extract_limit(self, query: str) -> Optional[int]:
        """Extract limit value from the query."""
        # Pattern for .limit(n)
        limit_pattern = r'\.limit\s*\(\s*(\d+)\s*\)'
        
        match = re.search(limit_pattern, query)
        if match:
            try:
                return int(match.group(1))
            except ValueError:
                raise ParseError(f"Invalid limit value: {match.group(1)}")
        
        return None
