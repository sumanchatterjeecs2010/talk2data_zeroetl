#!/usr/bin/env python3
"""
Script to fix ZeroETL pipeline constructor call in main.py
"""
import re

def fix_zeroetl_constructor():
    """Fix ZeroETL pipeline constructor call in main.py"""
    main_py_path = "main.py"
    
    # Read the file
    with open(main_py_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Replace the ZeroETL pipeline creation
    pattern = r'# Create LLM service based on provider and model\n\s+llm_service = LLMFactory\.create_service\(provider=provider, model=model\)\n\s+\n\s+# Create ZeroETL pipeline\n\s+from services\.zeroetl_pipeline import ZeroETLPipeline\n\s+zeroetl_pipeline = ZeroETLPipeline\(llm_service, duckdb_service, neo4j_service\)'
    replacement = '''# Create ZeroETL pipeline
        from services.zeroetl_pipeline import ZeroETLPipeline
        zeroetl_pipeline = ZeroETLPipeline(provider, model, duckdb_service, neo4j_service)'''
    
    new_content = re.sub(pattern, replacement, content, flags=re.DOTALL)
    
    # Write the file back
    with open(main_py_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    print("Fixed ZeroETL pipeline constructor call in main.py")

if __name__ == "__main__":
    fix_zeroetl_constructor()
