# Water Quality Index Calculator

A comprehensive web application for calculating water quality indices from heavy metal and water quality parameter data.

## 🌊 Features

- **6 Water Quality Indices**: HPI, HEI, MI, Cdeg, PIG, WQI
- **File Support**: CSV and Excel file upload
- **Unit Conversion**: Automatic conversion from mg/L or µg/L to ppb
- **Interactive UI**: Streamlit-based frontend
- **RESTful API**: FastAPI backend for calculations
- **BIS Standards**: Based on Bureau of Indian Standards guidelines

## 📁 Project Structure

```
water_quality_calculator/
├── main.py                 # FastAPI backend
├── app.py                  # Streamlit frontend
├── requirements.txt        # Python dependencies
├── README.md              # Documentation
├── config/
│   ├── bis_standards.json  # BIS standard values
│   ├── metal_groups.json   # Metal categorization
│   └── formulas_config.json # Formula parameters
├── calculations/
│   ├── __init__.py
│   ├── hpi.py             # HPI calculation
│   ├── hei.py             # HEI calculation
│   ├── mi.py              # MI calculation
│   ├── cdeg.py            # Cdeg calculation
│   ├── pig.py             # PIG calculation
│   └── wqi.py             # WQI calculation
├── utils/
│   ├── __init__.py
│   ├── file_handler.py    # CSV/Excel reading
│   ├── unit_converter.py  # Unit conversions
│   └── template_generator.py # Template creation
└── templates/
    └── water_quality_template.csv
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
cd water_quality_calculator
pip install -r requirements.txt
```

### 2. Start the Backend (FastAPI)

```bash
uvicorn main:app --reload --port 8000
```

### 3. Start the Frontend (Streamlit)

In a new terminal:

```bash
streamlit run app.py
```

### 4. Open in Browser

- **Streamlit UI**: http://localhost:8501
- **FastAPI Docs**: http://localhost:8000/docs

## 📊 Water Quality Indices

### HPI (Heavy Metal Pollution Index)
- Formula: `HPI = Σ(Wi × Qi) / Σ(Wi)`
- Classification:
  - < 100: Low pollution
  - 100-200: Medium pollution
  - > 200: High pollution

### HEI (Heavy Metal Evaluation Index)
- Formula: `HEI = Σ(Vi / Si)`
- Classification:
  - < 10: Low contamination
  - 10-20: Medium contamination
  - > 20: High contamination

### MI (Metal Index)
- Formula: `MI = Σ(Vi / Si) / n`
- Classification:
  - < 1: Acceptable
  - > 1: Above permissible limits

### Cdeg (Degree of Contamination)
- Formula: `Cdeg = Σ(Cfi)` where `Cfi = (Vi / Si) - 1`
- Classification:
  - < 1: Low
  - 1-3: Medium
  - > 3: High

### PIG (Pollution Index of Groundwater)
- Formula: `PIG = √[(HPI/100)² + (HEI)²] / √2`
- Composite index combining HPI and HEI

### WQI (Water Quality Index)
- Formula: `WQI = Σ(Wi × qi) / Σ(Wi)`
- Classification:
  - < 50: Excellent
  - 50-100: Good
  - 100-200: Poor
  - > 200: Very Poor

## 📋 Data Format

### Required Metadata Columns
| Column | Description |
|--------|-------------|
| S.No | Sample number |
| State | State name |
| District | District name |
| Location | Location/Site name |
| Longitude | Longitude coordinate |
| Latitude | Latitude coordinate |
| Year | Year of sampling |

### Parameter Columns (use symbols)
- **Heavy Metals**: Hg, Cd, As, Pb, Se, Ni, Cr
- **Other Metals**: Al, Cu, Mo, Ag, Mn, Fe, Zn, Ba
- **Ions**: F, Ca, Cl, Mg, NO3, SO4
- **Physical**: TDS, NTU, Hazen, CaCO3
- **Chemical**: NH3-N, MBAS, B, NH2Cl, Cl2, Oil, etc.

## 🔧 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | API information |
| `/health` | GET | Health check |
| `/standards` | GET | Get BIS standards |
| `/download_template` | GET | Download CSV template |
| `/calculate_indices` | POST | Calculate water quality indices |

## 📝 Usage Example

### Using the API directly

```python
import requests

# Upload file and calculate indices
with open('water_data.csv', 'rb') as f:
    response = requests.post(
        'http://localhost:8000/calculate_indices',
        files={'file': f},
        data={'unit': 'mg/L'}
    )
    
results = response.json()
print(results)
```

### Using cURL

```bash
curl -X POST "http://localhost:8000/calculate_indices" \
  -F "file=@water_data.csv" \
  -F "unit=mg/L"
```

## 📚 BIS Standards

The application uses Bureau of Indian Standards (BIS) guidelines for:
- Ideal values (Ii)
- Maximum permissible limits (Si)
- All values are standardized to ppb (parts per billion)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 📄 License

This project is developed for water quality assessment based on scientific methodologies and BIS standards.

## 🙏 Acknowledgments

- Bureau of Indian Standards (BIS) for water quality guidelines
- Scientific literature for index calculation methodologies
