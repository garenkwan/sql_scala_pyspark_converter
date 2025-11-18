"""
SQL query parser that converts SQL queries to intermediate representation.

This module uses the sqlparse library to tokenize and parse SQL queries,
extracting components like SELECT columns, FROM tables, WHERE conditions,
JOINs, GROUP BY, and ORDER BY clauses.
"""

import sqlparse
from sqlparse.sql import IdentifierList, Identifier, Where, Token, Parenthesis
from sqlparse.tokens import Keyword, DML
from typing import List, Tuple, Optional

from ..models import Column, Table, JoinClause, QueryIR
from ..exceptions import ParseError


class SQLParser:
    """
    Parser for SQL queries that converts them to intermediate representation.
    
    This parser handles standard SQL SELECT queries including:
    - SELECT with column lists and aliases
    - FROM clauses with table references
    - WHERE conditions
    - JOIN operations (INNER, LEFT, RIGHT, FULL)
    - GROUP BY clauses
    - ORDER BY clauses with ASC/DESC
    """
    
    def parse(self, query: str) -> QueryIR:
        """
        Parse a SQL query and return its intermediate representation.
        
        Args:
            query: SQL query string to parse
            
        Returns:
            QueryIR object representing the parsed query
            
        Raises:
            ParseError: If the query has invalid SQL syntax or cannot be parsed
        """
        if not query or not query.strip():
            raise ParseError("Cannot parse empty query")
        
        try:
            # Parse the SQL query
            parsed = sqlparse.parse(query)
            if not parsed:
                raise ParseError("Failed to parse SQL query: no statements found")
            
            # Get the first statement
            statement = parsed[0]
            
            # Verify it's a SELECT statement
            if not self._is_select_statement(statement):
                raise ParseError("Only SELECT statements are supported")
            
            # Extract query components
            columns = self._extract_columns(statement)
            tables = self._extract_tables(statement)
            where_conditions = self._extract_where_conditions(statement)
            joins = self._extract_joins(statement)
            group_by = self._extract_group_by(statement)
            order_by = self._extract_order_by(statement)
            limit = self._extract_limit(statement)
            
            return QueryIR(
                tables=tables,
                columns=columns,
                where_conditions=where_conditions,
                joins=joins,
                group_by=group_by,
                order_by=order_by,
                limit=limit
            )
            
        except ParseError:
            raise
        except Exception as e:
            raise ParseError(f"Failed to parse SQL query: {str(e)}")
    
    def _is_select_statement(self, statement) -> bool:
        """Check if the statement is a SELECT query."""
        for token in statement.tokens:
            if token.ttype is DML and token.value.upper() == 'SELECT':
                return True
        return False
    
    def _extract_columns(self, statement) -> List[Column]:
        """Extract SELECT columns from the statement."""
        columns = []
        select_seen = False
        
        for token in statement.tokens:
            if token.ttype is DML and token.value.upper() == 'SELECT':
                select_seen = True
                continue
            
            if select_seen and token.ttype is not Keyword.DML:
                if isinstance(token, IdentifierList):
                    for identifier in token.get_identifiers():
                        columns.append(self._parse_column(identifier))
                elif isinstance(token, Identifier):
                    columns.append(self._parse_column(token))
                elif token.ttype is None and not token.is_whitespace:
                    # Handle simple column names
                    col_str = token.value.strip()
                    if col_str and col_str.upper() not in ('FROM', 'WHERE', 'GROUP', 'ORDER', 'LIMIT'):
                        columns.append(Column(name=col_str))
                
                # Stop at FROM keyword
                if token.ttype is Keyword and token.value.upper() == 'FROM':
                    break
        
        if not columns:
            raise ParseError("No columns found in SELECT clause")
        
        return columns
    
    def _parse_column(self, identifier) -> Column:
        """Parse a column identifier and extract name, alias, and expression."""
        if isinstance(identifier, Identifier):
            alias = identifier.get_alias()
            real_name = identifier.get_real_name()
            
            # Check if it's an expression (contains functions or operators)
            full_text = identifier.value
            if '(' in full_text or '+' in full_text or '-' in full_text or '*' in full_text or '/' in full_text:
                # It's an expression
                expression = real_name if not alias else full_text.split(' AS ')[0].strip()
                return Column(name=alias or real_name, alias=alias, expression=expression)
            else:
                return Column(name=real_name, alias=alias)
        else:
            # Simple column name
            col_name = str(identifier).strip()
            return Column(name=col_name)
    
    def _extract_tables(self, statement) -> List[Table]:
        """Extract FROM tables from the statement."""
        tables = []
        from_seen = False
        
        for token in statement.tokens:
            if token.ttype is Keyword and token.value.upper() == 'FROM':
                from_seen = True
                continue
            
            if from_seen:
                if isinstance(token, IdentifierList):
                    for identifier in token.get_identifiers():
                        table = self._parse_table(identifier)
                        if table:
                            tables.append(table)
                    break  # Stop after processing the identifier list
                elif isinstance(token, Identifier):
                    table = self._parse_table(token)
                    if table:
                        tables.append(table)
                    break  # Stop after processing the identifier
                elif token.ttype is None and not token.is_whitespace:
                    # Simple table name
                    table_name = token.value.strip()
                    if table_name and table_name.upper() not in ('WHERE', 'JOIN', 'INNER', 'LEFT', 'RIGHT', 'FULL', 'GROUP', 'ORDER', 'LIMIT'):
                        tables.append(Table(name=table_name))
                        break  # Stop after getting the table name
                
                # Stop at WHERE, JOIN, GROUP BY, ORDER BY, or LIMIT
                if token.ttype is Keyword and token.value.upper() in ('WHERE', 'GROUP', 'ORDER', 'LIMIT'):
                    break
                if token.ttype is Keyword and 'JOIN' in token.value.upper():
                    break
        
        if not tables:
            raise ParseError("No tables found in FROM clause")
        
        return tables
    
    def _parse_table(self, identifier) -> Optional[Table]:
        """Parse a table identifier and extract name and alias."""
        if isinstance(identifier, Identifier):
            alias = identifier.get_alias()
            real_name = identifier.get_real_name()
            return Table(name=real_name, alias=alias)
        else:
            table_name = str(identifier).strip()
            if table_name:
                return Table(name=table_name)
        return None
    
    def _extract_where_conditions(self, statement) -> List[str]:
        """Extract WHERE conditions from the statement."""
        conditions = []
        
        for token in statement.tokens:
            if isinstance(token, Where):
                # Get the condition text, removing the WHERE keyword
                condition_text = token.value
                if condition_text.upper().startswith('WHERE'):
                    condition_text = condition_text[5:].strip()
                
                # Split by AND/OR to get individual conditions
                # For now, store the entire WHERE clause as one condition
                if condition_text:
                    conditions.append(condition_text)
        
        return conditions
    
    def _extract_joins(self, statement) -> List[JoinClause]:
        """Extract JOIN clauses from the statement."""
        joins = []
        tokens = list(statement.tokens)
        
        i = 0
        while i < len(tokens):
            token = tokens[i]
            
            # Look for JOIN keywords
            if token.ttype is Keyword and 'JOIN' in token.value.upper():
                join_type = self._parse_join_type(token.value)
                
                # Next non-whitespace token should be the table
                table = None
                condition = ""
                
                j = i + 1
                while j < len(tokens):
                    next_token = tokens[j]
                    
                    if next_token.is_whitespace:
                        j += 1
                        continue
                    
                    # Get the table name
                    if table is None:
                        if isinstance(next_token, Identifier):
                            table = self._parse_table(next_token)
                        elif next_token.ttype is None:
                            table_name = next_token.value.strip()
                            if table_name:
                                table = Table(name=table_name)
                        j += 1
                        continue
                    
                    # Look for ON keyword
                    if next_token.ttype is Keyword and next_token.value.upper() == 'ON':
                        # Get the condition (next token)
                        k = j + 1
                        while k < len(tokens):
                            cond_token = tokens[k]
                            if cond_token.is_whitespace:
                                k += 1
                                continue
                            if cond_token.ttype is Keyword and cond_token.value.upper() in ('WHERE', 'GROUP', 'ORDER', 'LIMIT', 'JOIN', 'INNER', 'LEFT', 'RIGHT', 'FULL'):
                                break
                            condition += cond_token.value + " "
                            k += 1
                        condition = condition.strip()
                        break
                    
                    j += 1
                
                if table and condition:
                    joins.append(JoinClause(join_type=join_type, table=table, condition=condition))
                elif table:
                    # Join without explicit ON condition (might be implicit)
                    joins.append(JoinClause(join_type=join_type, table=table, condition=""))
            
            i += 1
        
        return joins
    
    def _parse_join_type(self, join_keyword: str) -> str:
        """Parse the join type from the JOIN keyword."""
        join_upper = join_keyword.upper()
        
        if 'LEFT' in join_upper:
            return 'left'
        elif 'RIGHT' in join_upper:
            return 'right'
        elif 'FULL' in join_upper:
            return 'full'
        elif 'INNER' in join_upper or join_upper == 'JOIN':
            return 'inner'
        else:
            return 'inner'  # Default to inner join
    
    def _extract_group_by(self, statement) -> List[str]:
        """Extract GROUP BY columns from the statement."""
        group_by = []
        tokens = list(statement.tokens)
        i = 0
        
        while i < len(tokens):
            token = tokens[i]
            
            # Check for 'GROUP BY' as a single token
            if token.ttype is Keyword and 'GROUP' in token.value.upper() and 'BY' in token.value.upper():
                # Next non-whitespace token should be the columns
                j = i + 1
                while j < len(tokens):
                    col_token = tokens[j]
                    if col_token.is_whitespace:
                        j += 1
                        continue
                    
                    # Stop at next keyword
                    if col_token.ttype is Keyword:
                        return group_by
                    
                    if isinstance(col_token, IdentifierList):
                        for identifier in col_token.get_identifiers():
                            col_name = str(identifier).strip()
                            if col_name:
                                group_by.append(col_name)
                        return group_by
                    elif isinstance(col_token, Identifier):
                        col_name = col_token.get_real_name()
                        if col_name:
                            group_by.append(col_name)
                        return group_by
                    elif col_token.ttype is None:
                        col_name = col_token.value.strip()
                        if col_name:
                            group_by.append(col_name)
                        return group_by
                    
                    j += 1
                return group_by
            
            i += 1
        
        return group_by
    
    def _extract_order_by(self, statement) -> List[Tuple[str, str]]:
        """Extract ORDER BY columns with direction from the statement."""
        order_by = []
        tokens = list(statement.tokens)
        i = 0
        
        while i < len(tokens):
            token = tokens[i]
            
            # Check for 'ORDER BY' as a single token
            if token.ttype is Keyword and 'ORDER' in token.value.upper() and 'BY' in token.value.upper():
                # Next non-whitespace token should be the columns
                j = i + 1
                while j < len(tokens):
                    col_token = tokens[j]
                    if col_token.is_whitespace:
                        j += 1
                        continue
                    
                    # Stop at LIMIT
                    if col_token.ttype is Keyword and col_token.value.upper() == 'LIMIT':
                        return order_by
                    
                    if isinstance(col_token, IdentifierList):
                        for identifier in col_token.get_identifiers():
                            col_name, direction = self._parse_order_column(str(identifier))
                            if col_name:
                                order_by.append((col_name, direction))
                        return order_by
                    elif isinstance(col_token, Identifier):
                        col_name = col_token.get_real_name()
                        # Check if the identifier value contains ASC/DESC
                        direction = 'asc'
                        if 'DESC' in col_token.value.upper():
                            direction = 'desc'
                        if col_name:
                            order_by.append((col_name, direction))
                        return order_by
                    elif col_token.ttype is None:
                        col_str = col_token.value.strip()
                        if col_str:
                            col_name, direction = self._parse_order_column(col_str)
                            if col_name:
                                order_by.append((col_name, direction))
                        return order_by
                    
                    j += 1
                return order_by
            
            i += 1
        
        return order_by
    
    def _parse_order_column(self, col_str: str) -> Tuple[str, str]:
        """Parse an ORDER BY column and extract name and direction."""
        parts = col_str.strip().split()
        col_name = parts[0]
        direction = 'asc'
        
        if len(parts) > 1 and parts[1].upper() in ('ASC', 'DESC'):
            direction = parts[1].lower()
        
        return col_name, direction
    
    def _extract_limit(self, statement) -> Optional[int]:
        """Extract LIMIT value from the statement."""
        limit_seen = False
        
        for token in statement.tokens:
            if token.ttype is Keyword and token.value.upper() == 'LIMIT':
                limit_seen = True
                continue
            
            if limit_seen and not token.is_whitespace:
                try:
                    return int(token.value.strip())
                except ValueError:
                    raise ParseError(f"Invalid LIMIT value: {token.value}")
        
        return None
