"""
Configuration manager for table name mappings.

This module handles loading and validation of YAML configuration files
that map SQL table names to Scala/PySpark DataFrame references.
"""

import yaml
from pathlib import Path
from typing import Dict, Optional

from .exceptions import ConfigurationError, MappingError


class TableMappings:
    """
    Manages table name mappings between SQL and Spark DataFrame references.
    
    This class loads table mappings from a YAML file and provides methods
    to translate between SQL table names and Scala/PySpark DataFrame variable names.
    
    The YAML file should have the following structure:
        version: "1.0"
        mappings:
          sql_table_name: "dataframe_reference"
          customers: "customerDF"
          orders: "orderDF"
    
    Attributes:
        yaml_path: Path to the YAML configuration file
        mappings: Dictionary mapping SQL table names to DataFrame references
        reverse_mappings: Dictionary mapping DataFrame references to SQL table names
    
    Example:
        >>> config = TableMappings("table_mappings.yaml")
        >>> config.get_scala_table("customers")
        'customerDF'
        >>> config.get_sql_table("customerDF")
        'customers'
    """
    
    def __init__(self, yaml_path: str):
        """
        Load and validate table mappings from YAML file.
        
        Args:
            yaml_path: Path to the YAML configuration file
            
        Raises:
            ConfigurationError: If the YAML file is invalid or malformed
        """
        self.yaml_path = Path(yaml_path)
        self.mappings: Dict[str, str] = {}
        self.reverse_mappings: Dict[str, str] = {}
        
        self._load_yaml()
        self._validate()
        self._build_reverse_mappings()
    
    def _load_yaml(self) -> None:
        """
        Load the YAML configuration file.
        
        Raises:
            ConfigurationError: If the file cannot be read or parsed
        """
        if not self.yaml_path.exists():
            raise ConfigurationError(
                f"Configuration file not found: {self.yaml_path}\n\n"
                f"Resolution: Create a table_mappings.yaml file with the following structure:\n"
                f"  version: \"1.0\"\n"
                f"  mappings:\n"
                f"    sql_table: \"dataframe_reference\"\n"
            )
        
        try:
            with open(self.yaml_path, 'r') as f:
                self.config = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ConfigurationError(
                f"Failed to parse YAML file: {self.yaml_path}\n"
                f"Error: {str(e)}\n\n"
                f"Resolution: Ensure the YAML file has valid syntax:\n"
                f"  - Use spaces for indentation (not tabs)\n"
                f"  - Ensure proper key: value format\n"
                f"  - Quote string values\n"
            )
        except Exception as e:
            raise ConfigurationError(
                f"Failed to read configuration file: {self.yaml_path}\n"
                f"Error: {str(e)}\n"
            )
    
    def _validate(self) -> None:
        """
        Validate the structure of the loaded YAML configuration.
        
        Raises:
            ConfigurationError: If required fields are missing or invalid
        """
        if self.config is None:
            raise ConfigurationError(
                f"Configuration file is empty: {self.yaml_path}\n\n"
                f"Resolution: Add the required structure:\n"
                f"  version: \"1.0\"\n"
                f"  mappings:\n"
                f"    sql_table: \"dataframe_reference\"\n"
            )
        
        if not isinstance(self.config, dict):
            raise ConfigurationError(
                f"Configuration file must contain a YAML dictionary\n\n"
                f"Resolution: Ensure the file structure is:\n"
                f"  version: \"1.0\"\n"
                f"  mappings:\n"
                f"    sql_table: \"dataframe_reference\"\n"
            )
        
        # Validate version field
        if 'version' not in self.config:
            raise ConfigurationError(
                f"Missing required field 'version' in {self.yaml_path}\n\n"
                f"Resolution: Add version field at the top of the file:\n"
                f"  version: \"1.0\"\n"
            )
        
        # Validate mappings field
        if 'mappings' not in self.config:
            raise ConfigurationError(
                f"Missing required field 'mappings' in {self.yaml_path}\n\n"
                f"Resolution: Add mappings section:\n"
                f"  mappings:\n"
                f"    sql_table: \"dataframe_reference\"\n"
            )
        
        if not isinstance(self.config['mappings'], dict):
            raise ConfigurationError(
                f"Field 'mappings' must be a dictionary in {self.yaml_path}\n\n"
                f"Resolution: Ensure mappings is formatted as:\n"
                f"  mappings:\n"
                f"    sql_table: \"dataframe_reference\"\n"
            )
        
        # Store the mappings
        self.mappings = self.config['mappings']
    
    def _build_reverse_mappings(self) -> None:
        """
        Build reverse lookup dictionary from DataFrame references to SQL table names.
        """
        self.reverse_mappings = {v: k for k, v in self.mappings.items()}
    
    def get_scala_table(self, sql_table: str) -> str:
        """
        Get Scala DataFrame reference for a SQL table name.
        
        Args:
            sql_table: SQL table name to look up
            
        Returns:
            Scala DataFrame variable name
            
        Raises:
            MappingError: If the table name is not found in mappings
            
        Example:
            >>> config.get_scala_table("customers")
            'customerDF'
        """
        if sql_table not in self.mappings:
            raise MappingError(
                f"Table '{sql_table}' not found in {self.yaml_path}\n\n"
                f"The SQL table '{sql_table}' does not have a mapping to a DataFrame reference.\n\n"
                f"Resolution: Add the following to your {self.yaml_path} file:\n"
                f"  mappings:\n"
                f"    {sql_table}: \"your_dataframe_name\"\n"
            )
        
        return self.mappings[sql_table]
    
    def get_sql_table(self, scala_table: str) -> str:
        """
        Get SQL table name for a Scala/PySpark DataFrame reference.
        
        This performs a reverse lookup from DataFrame variable name to SQL table name.
        
        Args:
            scala_table: Scala/PySpark DataFrame variable name to look up
            
        Returns:
            SQL table name
            
        Raises:
            MappingError: If the DataFrame reference is not found in mappings
            
        Example:
            >>> config.get_sql_table("customerDF")
            'customers'
        """
        if scala_table not in self.reverse_mappings:
            raise MappingError(
                f"DataFrame reference '{scala_table}' not found in {self.yaml_path}\n\n"
                f"The DataFrame reference '{scala_table}' does not have a mapping to a SQL table.\n\n"
                f"Resolution: Add a mapping in your {self.yaml_path} file:\n"
                f"  mappings:\n"
                f"    your_sql_table: \"{scala_table}\"\n"
            )
        
        return self.reverse_mappings[scala_table]
