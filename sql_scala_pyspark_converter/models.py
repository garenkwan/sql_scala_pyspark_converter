"""
Intermediate representation models for query conversion.

These dataclasses represent the common structure of queries across SQL, Scala, and PySpark,
allowing parsers to convert source queries into this IR and generators to produce target queries.
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple


@dataclass
class Column:
    """Represents a column reference or expression in a query."""
    
    name: str
    alias: Optional[str] = None
    expression: Optional[str] = None


@dataclass
class Table:
    """Represents a table or DataFrame reference."""
    
    name: str
    alias: Optional[str] = None


@dataclass
class JoinClause:
    """Represents a join operation between tables."""
    
    join_type: str  # "inner", "left", "right", "full"
    table: Table
    condition: str


@dataclass
class QueryIR:
    """
    Intermediate representation of a query.
    
    This structure captures the essential components of a query that can be
    represented across SQL, Scala Spark, and PySpark formats.
    """
    
    tables: List[Table]
    columns: List[Column]
    where_conditions: List[str]
    joins: List[JoinClause]
    group_by: List[str]
    order_by: List[Tuple[str, str]]  # (column, direction: "asc" or "desc")
    limit: Optional[int] = None
