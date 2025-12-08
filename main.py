"""
Water Quality Index Calculator - FastAPI Backend

This API provides endpoints for calculating water quality indices
from uploaded CSV/Excel files containing water quality parameters.

Supported Indices:
- HPI (Heavy Metal Pollution Index)
- HEI (Heavy Metal Evaluation Index)
- MI (Metal Index)
- Cdeg (Degree of Contamination)
- PIG (Pollution Index of Groundwater)
- WQI (Water Quality Index)
"""

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any, Optional
from pathlib import Path
import json
import pandas as pd
from io import BytesIO
import logging

# Import calculation functions
from calculations import (
    calculate_hpi,
    calculate_hei,
    calculate_mi,
    calculate_cdeg,
    calculate_pig,
    calculate_wqi
)
from utils.file_handler import read_uploaded_file, validate_columns, get_parameter_columns
from utils.unit_converter import convert_to_ppb, validate_unit
from utils.template_generator import get_template_bytes

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Water Quality Index Calculator API",
    description="Calculate HPI, HEI, MI, Cdeg, PIG, and WQI from water quality data",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load BIS standards
CONFIG_PATH = Path(__file__).parent / 'config' / 'bis_standards.json'

def load_standards() -> List[Dict[str, Any]]:
    """Load BIS standards from configuration file."""
    try:
        with open(CONFIG_PATH, 'r') as f:
            data = json.load(f)
            return data.get('parameters', [])
    except FileNotFoundError:
        logger.error(f"BIS standards file not found: {CONFIG_PATH}")
        raise HTTPException(status_code=500, detail="Configuration file not found")
    except json.JSONDecodeError as e:
        logger.error(f"Error parsing BIS standards: {e}")
        raise HTTPException(status_code=500, detail="Error parsing configuration file")

# Metadata columns to exclude from conversion
METADATA_COLUMNS = ['S.No', 'State', 'District', 'Location', 'Longitude', 'Latitude', 'Year']


@app.get("/")
async def root():
    """Root endpoint - API information."""
    return {
        "message": "Water Quality Index Calculator API",
        "version": "1.0.0",
        "endpoints": {
            "/calculate_indices": "POST - Calculate water quality indices from uploaded file",
            "/download_template": "GET - Download CSV template",
            "/standards": "GET - Get BIS standards"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/standards")
async def get_standards():
    """Get BIS standards."""
    standards = load_standards()
    return {"standards": standards, "count": len(standards)}


@app.get("/download_template")
async def download_template(format: str = "csv"):
    """
    Download template file for data input.
    
    Args:
        format: File format ('csv' or 'xlsx')
    """
    try:
        template_bytes = get_template_bytes(format)
        
        if format.lower() == 'csv':
            media_type = "text/csv"
            filename = "water_quality_template.csv"
        else:
            media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            filename = "water_quality_template.xlsx"
        
        return StreamingResponse(
            BytesIO(template_bytes),
            media_type=media_type,
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except Exception as e:
        logger.error(f"Error generating template: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/calculate_indices")
async def calculate_indices(
    file: UploadFile = File(..., description="CSV or Excel file with water quality data"),
    unit: str = Form(..., description="Input unit: 'mg/L' or 'µg/L'")
):
    """
    Calculate water quality indices from uploaded file.
    
    Args:
        file: CSV or Excel file containing water quality parameters
        unit: Unit of measurement ('mg/L' or 'µg/L')
    
    Returns:
        JSON with calculated indices for each sample row
    """
    try:
        # Validate unit
        if not validate_unit(unit):
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid unit: {unit}. Use 'mg/L' or 'µg/L'"
            )
        
        # Read uploaded file
        logger.info(f"Processing file: {file.filename}")
        content = await file.read()
        df = read_uploaded_file(BytesIO(content), file.filename)
        
        # Validate required columns
        is_valid, missing = validate_columns(df)
        if not is_valid:
            raise HTTPException(
                status_code=400,
                detail=f"Missing required columns: {missing}"
            )
        
        # Load standards
        standards = load_standards()
        
        # Get parameter columns
        param_cols = get_parameter_columns(df)
        logger.info(f"Found {len(param_cols)} parameter columns")
        
        # Process each row
        results = []
        
        for idx, row in df.iterrows():
            try:
                # Convert units to ppb for parameter columns
                data_row = {}
                for col in param_cols:
                    value = row[col]
                    if pd.notna(value):
                        try:
                            numeric_value = float(value)
                            data_row[col] = convert_to_ppb(numeric_value, unit)
                        except (ValueError, TypeError):
                            continue
                
                # Calculate all indices
                hpi = calculate_hpi(data_row, standards)
                hei = calculate_hei(data_row, standards)
                mi = calculate_mi(data_row, standards)
                cdeg = calculate_cdeg(data_row, standards)
                pig = calculate_pig(hpi, hei)
                wqi = calculate_wqi(data_row, standards)
                
                # Compile result
                result = {
                    'S.No': row.get('S.No', idx + 1),
                    'State': row.get('State', ''),
                    'District': row.get('District', ''),
                    'Location': row.get('Location', ''),
                    'Year': row.get('Year', ''),
                    'HPI': round(hpi, 2),
                    'HEI': round(hei, 2),
                    'MI': round(mi, 4),
                    'Cdeg': round(cdeg, 2),
                    'PIG': round(pig, 4),
                    'WQI': round(wqi, 2),
                    'HPI_Classification': get_classification('HPI', hpi),
                    'HEI_Classification': get_classification('HEI', hei),
                    'MI_Classification': get_classification('MI', mi),
                    'Cdeg_Classification': get_classification('Cdeg', cdeg),
                    'WQI_Classification': get_classification('WQI', wqi)
                }
                results.append(result)
                
            except Exception as e:
                logger.warning(f"Error processing row {idx}: {e}")
                # Add error result
                results.append({
                    'S.No': row.get('S.No', idx + 1),
                    'Location': row.get('Location', ''),
                    'Error': str(e)
                })
        
        logger.info(f"Successfully processed {len(results)} rows")
        
        return JSONResponse(content={
            "success": True,
            "message": f"Calculated indices for {len(results)} samples",
            "results": results
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error calculating indices: {e}")
        raise HTTPException(status_code=400, detail=str(e))


def get_classification(index_name: str, value: float) -> str:
    """
    Get classification string for an index value.
    
    Args:
        index_name: Name of the index
        value: Calculated index value
    
    Returns:
        Classification string
    """
    classifications = {
        'HPI': [
            (100, "Low pollution"),
            (200, "Medium pollution"),
            (float('inf'), "High pollution")
        ],
        'HEI': [
            (10, "Low contamination"),
            (20, "Medium contamination"),
            (float('inf'), "High contamination")
        ],
        'MI': [
            (1, "Acceptable"),
            (float('inf'), "Above permissible limits")
        ],
        'Cdeg': [
            (1, "Low contamination"),
            (3, "Medium contamination"),
            (float('inf'), "High contamination")
        ],
        'WQI': [
            (50, "Excellent"),
            (100, "Good"),
            (200, "Poor"),
            (float('inf'), "Very Poor")
        ]
    }
    
    if index_name not in classifications:
        return "N/A"
    
    for threshold, classification in classifications[index_name]:
        if value < threshold:
            return classification
    
    return classifications[index_name][-1][1]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
