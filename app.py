"""
Water Quality Index Calculator - Streamlit Frontend

This Streamlit application provides a user-friendly interface for:
- Uploading water quality data (CSV/Excel)
- Selecting measurement units
- Calculating water quality indices
- Downloading results
"""

import streamlit as st
import requests
import pandas as pd
from io import BytesIO, StringIO
from pathlib import Path
import json

# Page configuration
st.set_page_config(
    page_title="Water Quality Index Calculator",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Constants
API_BASE_URL = "http://localhost:8000"

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1E88E5;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        border-radius: 10px;
        padding: 1rem;
        margin: 0.5rem 0;
    }
    .stAlert > div {
        padding: 0.75rem 1rem;
    }
</style>
""", unsafe_allow_html=True)


def load_local_standards():
    """Load BIS standards from local config file."""
    config_path = Path(__file__).parent / 'config' / 'bis_standards.json'
    try:
        with open(config_path, 'r') as f:
            data = json.load(f)
            return data.get('parameters', [])
    except:
        return []


def generate_local_template():
    """Generate template DataFrame locally."""
    standards = load_local_standards()
    
    # Metadata columns
    columns = ['S.No', 'State', 'District', 'Location', 'Longitude', 'Latitude', 'Year']
    
    # Add parameter symbols
    for param in standards:
        columns.append(param['symbol'])
    
    # Create example row
    example_data = {
        'S.No': [1],
        'State': ['Example State'],
        'District': ['Example District'],
        'Location': ['Example Location'],
        'Longitude': [77.5946],
        'Latitude': [12.9716],
        'Year': [2024]
    }
    
    for param in standards:
        example_data[param['symbol']] = [None]
    
    return pd.DataFrame(example_data)


def check_api_health():
    """Check if the FastAPI backend is running."""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=2)
        return response.status_code == 200
    except:
        return False


# Main App
def main():
    # Header
    st.markdown('<div class="main-header">🌊 Water Quality Index Calculator</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-header">Calculate HPI, HEI, MI, Cdeg, PIG, and WQI from water quality data</div>',
        unsafe_allow_html=True
    )
    
    # Sidebar
    with st.sidebar:
        st.header("📋 Instructions")
        st.markdown("""
        1. **Download** the template CSV file
        2. **Fill in** your water quality data
        3. **Upload** the completed file
        4. **Select** the measurement unit
        5. **Click** Calculate to get indices
        """)
        
        st.divider()
        
        # API Status
        st.subheader("🔌 API Status")
        api_status = check_api_health()
        if api_status:
            st.success("✅ Backend is running")
        else:
            st.error("❌ Backend not available")
            st.info("Start the backend with:\n`uvicorn main:app --reload`")
        
        st.divider()
        
        # Download Template
        st.subheader("📥 Download Template")
        
        template_df = generate_local_template()
        csv_template = template_df.to_csv(index=False)
        
        st.download_button(
            label="⬇️ Download CSV Template",
            data=csv_template,
            file_name="water_quality_template.csv",
            mime="text/csv",
            use_container_width=True
        )
        
        st.divider()
        
        # Index Information
        st.subheader("📊 Index Information")
        with st.expander("View Index Details"):
            st.markdown("""
            **HPI** - Heavy Metal Pollution Index
            - < 100: Low pollution
            - 100-200: Medium pollution
            - > 200: High pollution
            
            **HEI** - Heavy Metal Evaluation Index
            - < 10: Low contamination
            - 10-20: Medium contamination
            - > 20: High contamination
            
            **MI** - Metal Index
            - < 1: Acceptable
            - > 1: Above permissible limits
            
            **Cdeg** - Degree of Contamination
            - < 1: Low
            - 1-3: Medium
            - > 3: High
            
            **PIG** - Pollution Index of Groundwater
            - Composite index of HPI and HEI
            
            **WQI** - Water Quality Index
            - < 50: Excellent
            - 50-100: Good
            - 100-200: Poor
            - > 200: Very Poor
            """)
    
    # Main content area
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("📁 Upload Data File")
        uploaded_file = st.file_uploader(
            "Choose a CSV or Excel file",
            type=['csv', 'xlsx', 'xls'],
            help="Upload your water quality data file following the template format"
        )
    
    with col2:
        st.subheader("⚙️ Settings")
        unit = st.selectbox(
            "Select Input Unit",
            options=["mg/L", "µg/L"],
            help="Unit of measurement for parameters in your file"
        )
        
        st.info(f"💡 Selected unit: **{unit}**\n\nValues will be converted to ppb for calculations.")
    
    # File Preview and Processing
    if uploaded_file is not None:
        st.success(f"✅ File uploaded: **{uploaded_file.name}**")
        
        # Read and preview data
        try:
            if uploaded_file.name.endswith('.csv'):
                df_preview = pd.read_csv(uploaded_file)
            else:
                df_preview = pd.read_excel(uploaded_file)
            
            # Reset file pointer for later use
            uploaded_file.seek(0)
            
            # Data Preview
            st.subheader("👀 Data Preview")
            st.dataframe(df_preview.head(10), use_container_width=True)
            
            st.caption(f"Showing first {min(10, len(df_preview))} of {len(df_preview)} rows | {len(df_preview.columns)} columns")
            
            # Calculate Button
            st.divider()
            
            col_btn1, col_btn2, col_btn3 = st.columns([1, 2, 1])
            
            with col_btn2:
                calculate_btn = st.button(
                    "🧮 Calculate Water Quality Indices",
                    type="primary",
                    use_container_width=True
                )
            
            if calculate_btn:
                if not api_status:
                    st.error("❌ Backend API is not running. Please start the FastAPI server first.")
                    st.code("uvicorn main:app --reload --port 8000", language="bash")
                else:
                    with st.spinner("🔄 Calculating indices... Please wait."):
                        try:
                            # Prepare file for upload
                            uploaded_file.seek(0)
                            files = {"file": (uploaded_file.name, uploaded_file.getvalue())}
                            data = {"unit": unit}
                            
                            # Send request to API
                            response = requests.post(
                                f"{API_BASE_URL}/calculate_indices",
                                files=files,
                                data=data,
                                timeout=60
                            )
                            
                            if response.status_code == 200:
                                result_data = response.json()
                                
                                if result_data.get("success"):
                                    results = result_data.get("results", [])
                                    
                                    st.success(f"✅ {result_data.get('message', 'Calculation complete!')}")
                                    
                                    # Display Results
                                    st.subheader("📊 Calculation Results")
                                    
                                    results_df = pd.DataFrame(results)
                                    
                                    # Summary metrics
                                    st.markdown("### 📈 Summary Statistics")
                                    
                                    metric_cols = st.columns(6)
                                    indices = ['HPI', 'HEI', 'MI', 'Cdeg', 'PIG', 'WQI']
                                    
                                    for i, idx in enumerate(indices):
                                        if idx in results_df.columns:
                                            with metric_cols[i]:
                                                avg_val = results_df[idx].mean()
                                                st.metric(
                                                    label=f"Avg {idx}",
                                                    value=f"{avg_val:.2f}"
                                                )
                                    
                                    # Full results table
                                    st.markdown("### 📋 Detailed Results")
                                    
                                    # Reorder columns for better display
                                    display_cols = ['S.No', 'Location', 'State', 'District', 'Year',
                                                   'HPI', 'HPI_Classification',
                                                   'HEI', 'HEI_Classification',
                                                   'MI', 'MI_Classification',
                                                   'Cdeg', 'Cdeg_Classification',
                                                   'PIG', 'WQI', 'WQI_Classification']
                                    
                                    # Filter to existing columns
                                    display_cols = [c for c in display_cols if c in results_df.columns]
                                    
                                    st.dataframe(
                                        results_df[display_cols],
                                        use_container_width=True,
                                        height=400
                                    )
                                    
                                    # Download Results
                                    st.markdown("### 💾 Download Results")
                                    
                                    col_dl1, col_dl2 = st.columns(2)
                                    
                                    with col_dl1:
                                        csv_results = results_df.to_csv(index=False)
                                        st.download_button(
                                            label="⬇️ Download Results (CSV)",
                                            data=csv_results,
                                            file_name="water_quality_indices_results.csv",
                                            mime="text/csv",
                                            use_container_width=True
                                        )
                                    
                                    with col_dl2:
                                        # Excel download
                                        excel_buffer = BytesIO()
                                        results_df.to_excel(excel_buffer, index=False, engine='openpyxl')
                                        excel_buffer.seek(0)
                                        
                                        st.download_button(
                                            label="⬇️ Download Results (Excel)",
                                            data=excel_buffer.getvalue(),
                                            file_name="water_quality_indices_results.xlsx",
                                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                            use_container_width=True
                                        )
                                    
                                    # Interpretation Guide
                                    st.markdown("### 📖 Results Interpretation")
                                    
                                    with st.expander("View Classification Guide", expanded=True):
                                        interp_cols = st.columns(3)
                                        
                                        with interp_cols[0]:
                                            st.markdown("""
                                            **HPI (Heavy Metal Pollution Index)**
                                            | Range | Classification |
                                            |-------|----------------|
                                            | < 100 | 🟢 Low pollution |
                                            | 100-200 | 🟡 Medium pollution |
                                            | > 200 | 🔴 High pollution |
                                            """)
                                            
                                            st.markdown("""
                                            **HEI (Heavy Metal Evaluation Index)**
                                            | Range | Classification |
                                            |-------|----------------|
                                            | < 10 | 🟢 Low contamination |
                                            | 10-20 | 🟡 Medium contamination |
                                            | > 20 | 🔴 High contamination |
                                            """)
                                        
                                        with interp_cols[1]:
                                            st.markdown("""
                                            **MI (Metal Index)**
                                            | Range | Classification |
                                            |-------|----------------|
                                            | < 1 | 🟢 Acceptable |
                                            | > 1 | 🔴 Above limits |
                                            """)
                                            
                                            st.markdown("""
                                            **Cdeg (Degree of Contamination)**
                                            | Range | Classification |
                                            |-------|----------------|
                                            | < 1 | 🟢 Low |
                                            | 1-3 | 🟡 Medium |
                                            | > 3 | 🔴 High |
                                            """)
                                        
                                        with interp_cols[2]:
                                            st.markdown("""
                                            **WQI (Water Quality Index)**
                                            | Range | Classification |
                                            |-------|----------------|
                                            | < 50 | 🟢 Excellent |
                                            | 50-100 | 🟢 Good |
                                            | 100-200 | 🟡 Poor |
                                            | > 200 | 🔴 Very Poor |
                                            """)
                                else:
                                    st.error(f"❌ Calculation failed: {result_data.get('message', 'Unknown error')}")
                            
                            else:
                                error_detail = response.json().get('detail', 'Unknown error')
                                st.error(f"❌ Error: {error_detail}")
                        
                        except requests.exceptions.ConnectionError:
                            st.error("❌ Could not connect to the backend API. Please ensure the FastAPI server is running.")
                            st.code("uvicorn main:app --reload --port 8000", language="bash")
                        
                        except requests.exceptions.Timeout:
                            st.error("❌ Request timed out. Please try again with a smaller file.")
                        
                        except Exception as e:
                            st.error(f"❌ An error occurred: {str(e)}")
        
        except Exception as e:
            st.error(f"❌ Error reading file: {str(e)}")
    
    else:
        # Show instructions when no file is uploaded
        st.info("👆 Please upload a CSV or Excel file to get started.")
        
        # Show example format
        with st.expander("📋 View Required Data Format"):
            st.markdown("""
            Your data file should include the following columns:
            
            **Metadata columns (required):**
            - `S.No` - Sample number
            - `State` - State name
            - `District` - District name
            - `Location` - Location/Site name
            - `Longitude` - Longitude coordinate
            - `Latitude` - Latitude coordinate
            - `Year` - Year of sampling
            
            **Parameter columns (use chemical symbols):**
            - Heavy metals: `Hg`, `Cd`, `As`, `Pb`, `Se`, `Ni`, `Cr`
            - Other metals: `Al`, `Cu`, `Mo`, `Ag`, `Mn`, `Fe`, `Zn`, `Ba`
            - Ions: `F`, `Ca`, `Cl`, `Mg`, `NO3`, `SO4`
            - Physical: `TDS`, `NTU`, `Hazen`, `CaCO3`
            - And more...
            
            💡 **Tip:** Download the template from the sidebar to see all available parameters.
            """)
    
    # Footer
    st.divider()
    st.markdown(
        """
        <div style='text-align: center; color: #888; font-size: 0.9rem;'>
        <p>💧 Water Quality Index Calculator | Based on BIS (Bureau of Indian Standards) guidelines</p>
        <p>Developed for comprehensive water quality assessment</p>
        </div>
        """,
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()
