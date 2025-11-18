"""
PySpark parser that converts PySpark DataFrame operations to intermediate representation.

This module parses PySpark DataFrame method chains and extracts components like
select, filter, join, groupBy, and orderBy operations, converting them to the
common intermediate representation.
"""

import re
from typing import List, Tuple, Optional

from ..models import Column, Table, JoinClause, QueryIR
from ..exceptions import ParseError, UnsupportedOperationError


class PySparkParser:
    """
    Parser for PySpark DataFrame operations.
    
    This parser handles PySpark DataFrame method chains including:
    - .select() with column references (col("column"))
    - .filter() or .where() with conditions
    - .join() operations with join types
    - .groupBy() with aggregations
    - .orderBy() with asc/desc
    """
    
    def parse(self, query: str) -> QueryIR:
        """
        Parse a PySpark query and return its intermediate representation.
        
        Args:
            query: PySpark code string to parse
            
        Returns:
            QueryIR object representing the parsed query
            
        Raises:
            ParseError: If the query has invalid PySpark syntax or cannot be parsed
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
            raise ParseError(f"Failed to parse PySpark query: {str(e)}")
    
    def _extract_tables(self, query: str) -> List[Table]:
        """Extract DataFrame references from the query."""
        tables = []
        
        # Look for DataFrame variable at the start or after assignment
        # Pattern: variable_name.method or variable_name = ...
        
        # Try to find the base DataFrame reference
        # Pattern 1: variableName.method
        match = re.search(r'(\w+)\s*\.(?:select|filter|where|join|groupBy|orderBy|limit)', query)
        if match:
            df_name = match.group(1)
            # Skip common Python keywords and function names
            if df_name not in ('def', 'class', 'import', 'from', 'col', 'lit', 'when'):
                tables.append(Table(name=df_name))
        
        # If no table found, try to extract from assignment
        if not tables:
            match = re.search(r'(\w+)\s*=', query)
            if match:
                df_name = match.group(1)
                # Skip common keywords
                if df_name not in ('def', 'class', 'import', 'from'):
                    tables.append(Table(name=df_name))
        
        # If still no table found, raise error
        if not tables:
            raise ParseError("No DataFrame reference found in PySpark query")
        
        return tables
    
    def _extract_columns(self, query: str) -> List[Column]:
        """Extract columns from .select() method."""
        columns = []
        
        # Pattern for .select(...) - need to handle nested parentheses
        # Use a more robust approach to find the select content
        select_match = re.search(r'\.select\s*\(', query)
        if select_match:
            # Find the matching closing parenthesis
            start_pos = select_match.end()
            paren_count = 1
            end_pos = start_pos
            
            while end_pos < len(query) and paren_count > 0:
                if query[end_pos] == '(':
                    paren_count += 1
                elif query[end_pos] == ')':
                    paren_count -= 1
                end_pos += 1
            
            select_content = query[start_pos:end_pos-1]
            
            # Handle column aliases first: col("column").alias("alias")
            alias_pattern = r'(?:F\.)?col\s*\(\s*["\']([^"\']+)["\']\s*\)\s*\.alias\s*\(\s*["\']([^"\']+)["\']\s*\)'
            for alias_match in re.finditer(alias_pattern, select_content):
                col_name = alias_match.group(1)
                alias = alias_match.group(2)
                columns.append(Column(name=col_name, alias=alias))
            
            # Extract individual columns - Handle col("column") syntax
            col_func_pattern = r'(?:F\.)?col\s*\(\s*["\']([^"\']+)["\']\s*\)'
            for col_match in re.finditer(col_func_pattern, select_content):
                col_name = col_match.group(1)
                # Skip if already added with alias
                if not any(c.name == col_name for c in columns):
                    columns.append(Column(name=col_name))
            
            # Handle string literals for column names: "column" or 'column'
            # Only if no col() functions were found
            if not columns:
                string_col_pattern = r'["\']([^"\']+)["\']'
                for col_match in re.finditer(string_col_pattern, select_content):
                    col_name = col_match.group(1)
                    if not any(c.name == col_name for c in columns):
                        columns.append(Column(name=col_name))
        
        # If no columns found, return all columns (SELECT *)
        if not columns:
            columns.append(Column(name="*"))
        
        return columns
    
    def _extract_where_conditions(self, query: str) -> List[str]:
        """Extract filter/where conditions from the query."""
        conditions = []
        
        # Find .filter(...) or .where(...) with proper parenthesis matching
        filter_matches = list(re.finditer(r'\.(?:filter|where)\s*\(', query))
        
        for match in filter_matches:
            # Find the matching closing parenthesis
            start_pos = match.end()
            paren_count = 1
            end_pos = start_pos
            
            while end_pos < len(query) and paren_count > 0:
                if query[end_pos] == '(':
                    paren_count += 1
                elif query[end_pos] == ')':
                    paren_count -= 1
                end_pos += 1
            
            condition = query[start_pos:end_pos-1].strip()
            
            # Convert PySpark syntax to SQL-like syntax for IR
            # Replace col("column") with column first
            condition = re.sub(r'(?:F\.)?col\s*\(\s*["\']([^"\']+)["\']\s*\)', r'\1', condition)
            # Replace == with =
            condition = re.sub(r'==', '=', condition)
            # Replace != stays as !=
            # Replace & with AND
            condition = re.sub(r'\s+&\s+', ' AND ', condition)
            # Replace | with OR
            condition = re.sub(r'\s+\|\s+', ' OR ', condition)
            
            if condition:
                conditions.append(condition)
        
        return conditions
    
    def _extract_joins(self, query: str) -> List[JoinClause]:
        """Extract join operations from the query."""
        joins = []
        
        # Pattern for .join(df, condition, how) or .join(df, condition) or .join(df, on="column")
        # More flexible pattern to handle various join formats
        join_pattern = r'\.join\s*\(\s*(\w+)\s*(?:,\s*(.*?))?\s*(?:,\s*["\'](\w+)["\'])?\s*\)'
        
        for match in re.finditer(join_pattern, query):
            table_name = match.group(1)
            condition = match.group(2) if match.group(2) else ""
            join_type = match.group(3) if match.group(3) else "inner"
            
            # Clean up condition
            if condition:
                # Check if it's an "on" parameter
                on_match = re.search(r'on\s*=\s*["\']([^"\']+)["\']', condition)
                if on_match:
                    condition = on_match.group(1)
                else:
                    # Convert PySpark syntax to SQL-like syntax
                    condition = re.sub(r'==', '=', condition)
                    # Replace & with AND
                    condition = re.sub(r'\s+&\s+', ' AND ', condition)
                    # Replace | with OR
                    condition = re.sub(r'\s+\|\s+', ' OR ', condition)
                    # Replace col("column") with column
                    condition = re.sub(r'(?:F\.)?col\s*\(\s*["\']([^"\']+)["\']\s*\)', r'\1', condition)
                condition = condition.strip()
            
            # Normalize join type
            join_type = join_type.lower()
            if join_type not in ('inner', 'left', 'right', 'full', 'left_outer', 'right_outer', 'full_outer', 'outer'):
                join_type = 'inner'
            
            # Convert outer join types to standard names
            if join_type in ('left_outer', 'leftouter'):
                join_type = 'left'
            elif join_type in ('right_outer', 'rightouter'):
                join_type = 'right'
            elif join_type in ('full_outer', 'fullouter', 'outer'):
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
            
            # Extract column names from col("column") syntax
            col_func_pattern = r'(?:F\.)?col\s*\(\s*["\']([^"\']+)["\']\s*\)'
            for col_match in re.finditer(col_func_pattern, groupby_content):
                col_name = col_match.group(1)
                group_by.append(col_name)
            
            # Extract string literals: "column" or 'column'
            string_col_pattern = r'(?<![.\w])["\']([^"\']+)["\']'
            for col_match in re.finditer(string_col_pattern, groupby_content):
                col_name = col_match.group(1)
                if col_name not in group_by:
                    # Make sure it's not part of col() we already processed
                    if f'col("{col_name}")' not in groupby_content and f"col('{col_name}')" not in groupby_content:
                        group_by.append(col_name)
            
            # Extract simple column names (without quotes) as fallback
            if not group_by:
                simple_cols = re.findall(r'\b(\w+)\b', groupby_content)
                for col in simple_cols:
                    if col not in ('col', 'groupBy', 'F') and col not in group_by:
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
            
            # Look for .asc() or .desc() methods
            # Pattern: col("column").asc() or col("column").desc()
            asc_desc_pattern = r'(?:F\.)?col\s*\(\s*["\']([^"\']+)["\']\s*\)\s*\.\s*(asc|desc)\s*\(\s*\)'
            for col_match in re.finditer(asc_desc_pattern, orderby_content):
                col_name = col_match.group(1)
                direction = col_match.group(2).lower()
                order_by.append((col_name, direction))
            
            # If no explicit asc/desc, look for plain column references (default to asc)
            if not order_by:
                # col("column") syntax
                col_func_pattern = r'(?:F\.)?col\s*\(\s*["\']([^"\']+)["\']\s*\)'
                for col_match in re.finditer(col_func_pattern, orderby_content):
                    col_name = col_match.group(1)
                    order_by.append((col_name, 'asc'))
                
                # String literals: "column" or 'column'
                if not order_by:
                    string_col_pattern = r'(?<![.\w])["\']([^"\']+)["\']'
                    for col_match in re.finditer(string_col_pattern, orderby_content):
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
