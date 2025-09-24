#!/usr/bin/env python3
"""
Script to add ZeroETL endpoint to main.py
"""
import re

def add_zeroetl_endpoint():
    """Add ZeroETL endpoint to main.py"""
    main_py_path = "main.py"
    
    # Read the file
    with open(main_py_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Find the location to insert the ZeroETL endpoint
    # Look for the end of the upload-structured endpoint
    pattern = r'(    except Exception as e:\s+return JSONResponse\(status_code=500, content=\{"status": "error", "message": str\(e\)\}\))\s+(\n\n@app\.get\("/api/duckdb-catalog"\))'
    
    # ZeroETL endpoint code
    zeroetl_endpoint = '''
@app.post("/api/upload-csv-zeroetl")
async def upload_csv_zeroetl(
    file: UploadFile = File(...),
    business_context: str = Form(""),
    provider: str = Form("openai"),
    model: str = Form("gpt-4o"),
    user_id: str = Depends(get_user_id)
):
    """
    Upload CSV file and process through ZeroETL pipeline.
    Creates intelligent views across demo, federation, analytics, and semantic layers.
    """
    try:
        # Validate file type
        if not file.filename or not file.filename.lower().endswith('.csv'):
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": "Only CSV files are supported for ZeroETL processing"
                }
            )
        
        # Save uploaded file to demo_data directory (for structured data)
        upload_dir = DEMO_DATA_DIR
        os.makedirs(upload_dir, exist_ok=True)
        
        filename = secure_filename(file.filename)
        file_path = os.path.join(upload_dir, filename)
        
        # Read and save file content
        content = await file.read()
        if not content:
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": "Empty file uploaded"
                }
            )
        
        with open(file_path, 'wb') as f:
            f.write(content)
        
        logger.info(f"Saved CSV file to: {file_path}")
        
        # Create LLM service based on provider and model
        llm_service = LLMFactory.create_service(provider=provider, model=model)
        
        # Create ZeroETL pipeline
        from services.zeroetl_pipeline import ZeroETLPipeline
        zeroetl_pipeline = ZeroETLPipeline(llm_service, duckdb_service, neo4j_service)
        
        # Process through ZeroETL pipeline
        result = await zeroetl_pipeline.process_new_csv(file_path, business_context, user_id)
        
        # Refresh DuckDB catalog to include new views
        duckdb_service.refresh_catalog()
        
        # Format response with view information
        views_info = []
        for view in result.get("views_created", []):
            views_info.append({
                "schema": view["schema"],
                "view_name": view["view_name"],
                "type": view["type"],
                "description": view["description"]
            })
        
        return JSONResponse(
            status_code=200,
            content={
                "status": result["status"],
                "message": result["message"],
                "file_name": result["file_name"],
                "business_domain": result["business_domain"],
                "views_created": views_info,
                "entities_added": result["entities_added"],
                "zeroetl_processing": True
            }
        )
        
    except Exception as e:
        logger.error(f"ZeroETL upload failed: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": f"ZeroETL processing failed: {str(e)}",
                "zeroetl_processing": True
            }
        )
'''
    
    # Replace the pattern with the ZeroETL endpoint
    replacement = r'\1' + zeroetl_endpoint + r'\2'
    
    new_content = re.sub(pattern, replacement, content, flags=re.DOTALL)
    
    # Write the file back
    with open(main_py_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    print("Added ZeroETL endpoint to main.py")

if __name__ == "__main__":
    add_zeroetl_endpoint()

