import os
import re
from typing import Dict, Any, List, Optional
import duckdb
import pandas as pd
from pathlib import Path
from config.config import DEMO_DATA_DIR, DEMO_DATABASE_DIR, DUCKDB_PATH
from config.logging_config import app_logger as logger

class DuckDBService:
    """Service to manage DuckDB as ZeroETL query engine over files and sqlite."""

    def __init__(self,
                 duckdb_path: Optional[str] = None,
                 demo_data_dir: Optional[str] = None,
                 demo_database_dir: Optional[str] = None) -> None:
        self.duckdb_path = duckdb_path or DUCKDB_PATH
        self.demo_data_dir = demo_data_dir or DEMO_DATA_DIR
        self.demo_database_dir = demo_database_dir or DEMO_DATABASE_DIR

        # Ensure directories exist
        Path(self.demo_data_dir).mkdir(parents=True, exist_ok=True)
        Path(self.demo_database_dir).mkdir(parents=True, exist_ok=True)
        Path(os.path.dirname(self.duckdb_path)).mkdir(parents=True, exist_ok=True)

        # Initialize connection
        self.con = duckdb.connect(self.duckdb_path)

        # Register base paths as variables
        self.con.execute("SET home_directory='.';")
        logger.info(f"DuckDB initialized at {self.duckdb_path}")

        # Set pragmas for better UX
        self.con.execute("PRAGMA enable_progress_bar=false;")

        # SQLite support - simplified approach
        self.sqlite_available = False
        logger.info("SQLite extension support disabled - using CSV-only mode for ZeroETL functionality")
        logger.info("CSV files will be accessible through DuckDB views in the 'demo' schema")

        # Create default schemas
        self.con.execute("CREATE SCHEMA IF NOT EXISTS demo;")
        self.con.execute("CREATE SCHEMA IF NOT EXISTS ext;")

    def extract_table_names(self, sql: str) -> List[str]:
        """Extract table/view names from SQL query."""
        try:
            # Convert to lowercase for case-insensitive matching
            sql_lower = sql.lower()
            
            # Remove comments and normalize whitespace
            sql_clean = re.sub(r'--.*$', '', sql_lower, flags=re.MULTILINE)
            sql_clean = re.sub(r'/\*.*?\*/', '', sql_clean, flags=re.DOTALL)
            sql_clean = re.sub(r'\s+', ' ', sql_clean).strip()
            
            table_names = set()
            
            # Pattern to match FROM clauses (including JOINs)
            from_pattern = r'\b(?:from|join)\s+([a-zA-Z_][a-zA-Z0-9_.]*)'
            matches = re.findall(from_pattern, sql_clean)
            
            for match in matches:
                # Remove any schema prefix for display purposes
                table_name = match.split('.')[-1] if '.' in match else match
                table_names.add(table_name)
            
            # Also check for table names in INSERT, UPDATE, DELETE statements
            insert_pattern = r'\binsert\s+into\s+([a-zA-Z_][a-zA-Z0-9_.]*)'
            update_pattern = r'\bupdate\s+([a-zA-Z_][a-zA-Z0-9_.]*)'
            delete_pattern = r'\bdelete\s+from\s+([a-zA-Z_][a-zA-Z0-9_.]*)'
            
            for pattern in [insert_pattern, update_pattern, delete_pattern]:
                matches = re.findall(pattern, sql_clean)
                for match in matches:
                    table_name = match.split('.')[-1] if '.' in match else match
                    table_names.add(table_name)
            
            return list(table_names)
        except Exception as e:
            logger.warning(f"Error extracting table names from SQL: {e}")
            return []

    def refresh_catalog(self) -> None:
        """Auto-detect CSV/Parquet in demo_data and attach SQLite DBs as independent data sources."""
        # First, clean up orphaned views (views that reference deleted files)
        try:
            # Get all existing views in demo schema using DuckDB syntax
            existing_views = self.con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'demo'").fetchall()
            existing_view_names = [row[0] for row in existing_views]
            
            # Get all CSV files in demo_data directory
            csv_files = [csv.stem for csv in Path(self.demo_data_dir).glob("*.csv")]
            
            # Drop views that don't have corresponding CSV files
            for view_name in existing_view_names:
                if view_name not in csv_files:
                    try:
                        self.con.execute(f"DROP VIEW IF EXISTS demo.{view_name}")
                        logger.info(f"Dropped orphaned view: demo.{view_name}")
                        
                        # Also drop related views in other schemas that might reference this view
                        for schema in ['federation', 'analytics', 'semantic']:
                            try:
                                # Get views in the schema that contain the deleted view name
                                related_views = self.con.execute(f"SELECT table_name FROM information_schema.tables WHERE table_schema = '{schema}'").fetchall()
                                related_view_names = [row[0] for row in related_views]
                                
                                # Find views that contain the deleted view name
                                for related_view_name in related_view_names:
                                    if view_name in related_view_name:
                                        self.con.execute(f"DROP VIEW IF EXISTS {schema}.{related_view_name}")
                                        logger.info(f"Dropped related view: {schema}.{related_view_name}")
                            except Exception as e:
                                logger.warning(f"Failed to drop related views in {schema} for {view_name}: {e}")
                                
                    except Exception as e:
                        logger.warning(f"Failed to drop orphaned view demo.{view_name}: {e}")
        except Exception as e:
            logger.warning(f"Error cleaning up orphaned views: {e}")

        # Attach SQLite databases as independent data sources
        if self.sqlite_available:
            for file in Path(self.demo_database_dir).glob("*.db"):
                dbname = file.stem
                try:
                    # Attach SQLite database as a separate schema
                    self.con.execute(f"ATTACH IF NOT EXISTS '{file.as_posix()}' AS {dbname};")
                    logger.info(f"Attached SQLite database: {file} as schema {dbname}")
                except Exception as e:
                    logger.warning(f"Failed attaching {file}: {e}")
        else:
            logger.info("Skipping SQLite database attachment - SQLite support not available")

        # Create or replace views over CSV files
        for csv in Path(self.demo_data_dir).glob("*.csv"):
            view_name = f"demo.{csv.stem}"
            try:
                # Use explicit CSV parameters to handle line ending issues
                self.con.execute(f"""
                CREATE OR REPLACE VIEW {view_name} AS 
                SELECT * FROM read_csv('{csv.as_posix()}', 
                    header=true, 
                    delim=',', 
                    quote='"', 
                    escape='"', 
                    null_padding=true,
                    ignore_errors=true
                )
                """)
                logger.info(f"Registered CSV view: {view_name}")
            except Exception as e:
                logger.warning(f"Failed creating view for {csv}: {e}")

        # Rebuild layered views
        try:
            self._create_layers()
        except Exception as e:
            logger.warning(f"Failed to create layered views: {e}")

    def get_catalog(self) -> Dict[str, Any]:
        """Return schemas, tables, columns for duckdb + attached SQLite."""
        result: Dict[str, Any] = {"schemas": []}
        schemas = self.con.execute("SELECT schema_name FROM information_schema.schemata ORDER BY schema_name").fetchall()
        for (schema_name,) in schemas:
            tables = self.con.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema=? ORDER BY table_name",
                [schema_name]
            ).fetchall()
            tables_info = []
            for (table_name,) in tables:
                cols = self.con.execute(
                    "SELECT column_name, data_type FROM information_schema.columns WHERE table_schema=? AND table_name=? ORDER BY ordinal_position",
                    [schema_name, table_name]
                ).fetchall()
                tables_info.append({
                    "name": table_name,
                    "columns": [{"name": c, "type": t} for (c, t) in cols]
                })
            result["schemas"].append({
                "name": schema_name,
                "tables": tables_info
            })
        return result

    def run_sql(self, sql: str) -> Dict[str, Any]:
        """Execute SQL and return rows/columns with table names."""
        try:
            cur = self.con.execute(sql)
            cols = [d[0] for d in cur.description] if cur.description else []
            rows = cur.fetchall() if cur.description else []
            
            # Extract table names from the SQL query
            table_names = self.extract_table_names(sql)
            
            result = {
                "columns": cols, 
                "rows": rows,
                "table_names": table_names
            }
            
            logger.info(f"SQL executed successfully, found tables: {table_names}")
            return result
        except Exception as e:
            error_msg = str(e)
            logger.error(f"SQL execution failed: {error_msg}")
            
            # Provide user-friendly error messages for common issues
            if "does not exist" in error_msg.lower() or "no such table" in error_msg.lower():
                return {
                    "error": "Table and View do not exist",
                    "columns": [],
                    "rows": [],
                    "table_names": [],
                    "error_type": "table_not_found"
                }
            elif "syntax error" in error_msg.lower():
                return {
                    "error": f"SQL syntax error. {error_msg}",
                    "columns": [],
                    "rows": [],
                    "table_names": [],
                    "error_type": "syntax_error"
                }
            else:
                return {
                    "error": f"SQL execution failed. {error_msg}",
                    "columns": [],
                    "rows": [],
                    "table_names": [],
                    "error_type": "execution_error"
                }

    def _create_layers(self) -> None:
        """Create Federation, Analytics, and Semantic layer views."""
        # Schemas for layers
        self.con.execute("CREATE SCHEMA IF NOT EXISTS federation;")
        self.con.execute("CREATE SCHEMA IF NOT EXISTS analytics;")
        self.con.execute("CREATE SCHEMA IF NOT EXISTS semantic;")

        # Federation: join across CSV (demo.*) and SQLite schemas when available
        # Sales + Devices
        self.con.execute(
            """
            CREATE OR REPLACE VIEW federation.vw_sales_devices AS
            SELECT s.product, s.region, s.quarter, s.revenue_usd,
                   d.device_id, d.approval_year, d.units_shipped
            FROM demo.medtronics_sales s
            LEFT JOIN demo.medtronics_devices d
              ON d.product = s.product;
            """
        )

        # Procedures + Devices (using SQLite database as independent source)
        try:
            if self.sqlite_available:
                self.con.execute(
                    """
                    CREATE OR REPLACE VIEW federation.vw_procedures_devices AS
                    SELECT p.procedure_id, p.hospital_id, p.device_id, p.date, p.outcome,
                           d.product, d.approval_year
                    FROM medtronics.procedures p
                    LEFT JOIN demo.medtronics_devices d
                      ON d.device_id = p.device_id;
                    """
                )
                logger.info("Created federation.vw_procedures_devices view using SQLite database")
        except Exception as e:
            logger.info(f"Skipping procedures_devices view: {e}")

        # Analytics
        self.con.execute(
            """
            CREATE OR REPLACE VIEW analytics.vw_sales_by_region AS
            SELECT region, quarter, SUM(revenue_usd) AS total_revenue
            FROM demo.medtronics_sales
            GROUP BY region, quarter;
            """
        )

        try:
            if self.sqlite_available:
                self.con.execute(
                    """
                    CREATE OR REPLACE VIEW analytics.vw_device_success_rate AS
                    SELECT d.product,
                           ROUND(100.0 * SUM(CASE WHEN p.outcome = 'successful' THEN 1 ELSE 0 END) / NULLIF(COUNT(*),0), 2) AS success_rate_pct,
                           COUNT(*) AS total_procedures
                    FROM medtronics.procedures p
                    LEFT JOIN demo.medtronics_devices d ON d.device_id = p.device_id
                    GROUP BY d.product;
                    """
                )
                logger.info("Created analytics.vw_device_success_rate view using SQLite database")
        except Exception as e:
            logger.info(f"Skipping device_success_rate view: {e}")

        # Semantic: business-friendly KPIs
        self.con.execute(
            """
            CREATE OR REPLACE VIEW semantic.vw_medtronics_kpis AS
            WITH sales AS (
                SELECT SUM(revenue_usd) AS total_revenue
                FROM demo.medtronics_sales
            ),
            by_region AS (
                SELECT region, SUM(revenue_usd) AS revenue
                FROM demo.medtronics_sales
                GROUP BY region
            )
            SELECT s.total_revenue,
                   (SELECT region FROM by_region ORDER BY revenue DESC LIMIT 1) AS top_region
            FROM sales s;
            """
        )

