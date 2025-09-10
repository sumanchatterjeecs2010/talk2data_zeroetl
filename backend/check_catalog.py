#!/usr/bin/env python3

from services.duckdb_service import DuckDBService

def check_catalog():
    try:
        service = DuckDBService()
        catalog = service.get_catalog()
        
        print("Available schemas and tables:")
        for schema in catalog.get("schemas", []):
            schema_name = schema.get("name")
            if schema_name in ['demo', 'federation', 'analytics']:
                print(f"\nSchema: {schema_name}")
                for table in schema.get("tables", []):
                    table_name = table.get("name")
                    columns = [c["name"] for c in table.get("columns", [])]
                    print(f"  - {table_name}: {columns}")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_catalog()
