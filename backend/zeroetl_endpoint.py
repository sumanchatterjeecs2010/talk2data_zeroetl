"""
ZeroETL endpoint implementation
"""

import os
import logging
from fastapi import UploadFile, File, Form, Depends
from fastapi.responses import JSONResponse
from werkzeug.utils import secure_filename
from services.llm_service import LLMFactory
from services.duckdb_service import DuckDBService
from services.neo4j_service import Neo4jService
from services.zeroetl_pipeline import ZeroETLPipeline
from config.settings import DEMO_DATA_DIR

logger = logging.getLogger(__name__)

async def upload_csv_zeroetl(
    file: UploadFile = File(...),
    business_context: str = Form(""),
    provider: str = Form("openai"),
    model: str = Form("gpt-4o"),
    user_id: str = "default"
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

