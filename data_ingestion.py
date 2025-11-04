"""
Data ingestion module for Voryn agent.
Handles file reading, table detection, and initial data validation.
"""
import pandas as pd
import numpy as np
import json
import zipfile
import os
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
# Removed magic library dependency for Windows compatibility
MAGIC_AVAILABLE = False
import logging
from config import config

logger = logging.getLogger(__name__)

class FileIngest:
    """Handles file ingestion and initial data processing."""
    
    def __init__(self):
        self.supported_formats = config.supported_formats
        self.max_file_size = config.max_file_size_mb * 1024 * 1024
        
    def ingest_file(self, file_path: str) -> Dict[str, Any]:
        """
        Ingest a single file and return raw tables.
        
        Args:
            file_path: Path to the file to ingest
            
        Returns:
            Dictionary containing raw tables and metadata
        """
        try:
            file_path = Path(file_path)
            
            # Validate file exists and size
            if not file_path.exists():
                raise FileNotFoundError(f"File not found: {file_path}")
                
            file_size = file_path.stat().st_size
            if file_size > self.max_file_size:
                raise ValueError(f"File too large: {file_size} bytes (max: {self.max_file_size})")
            
            # Detect file type
            file_type = self._detect_file_type(file_path)
            
            # Read file based on type
            if file_type == "csv":
                return self._ingest_csv(file_path)
            elif file_type == "xlsx":
                return self._ingest_excel(file_path)
            elif file_type == "json":
                return self._ingest_json(file_path)
            elif file_type == "pdf":
                return self._ingest_pdf(file_path)
            elif file_type == "zip":
                return self._ingest_zip(file_path)
            else:
                raise ValueError(f"Unsupported file type: {file_type}")
                
        except Exception as e:
            logger.error(f"Error ingesting file {file_path}: {str(e)}")
            raise
    
    def _detect_file_type(self, file_path: Path) -> str:
        """Detect file type using magic numbers or file extension."""
        if MAGIC_AVAILABLE:
            try:
                mime_type = magic.from_file(str(file_path), mime=True)
                
                if mime_type == "text/csv":
                    return "csv"
                elif mime_type in ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", 
                                  "application/vnd.ms-excel"]:
                    return "xlsx"
                elif mime_type == "application/json":
                    return "json"
                elif mime_type == "application/pdf":
                    return "pdf"
                elif mime_type == "application/zip":
                    return "zip"
                else:
                    # Fallback to extension
                    ext = file_path.suffix.lower().lstrip('.')
                    if ext in self.supported_formats:
                        return ext
                    else:
                        raise ValueError(f"Unsupported file type: {mime_type}")
                        
            except Exception as e:
                logger.warning(f"Could not detect file type for {file_path}: {str(e)}")
                # Fallback to extension
                ext = file_path.suffix.lower().lstrip('.')
                if ext in self.supported_formats:
                    return ext
                else:
                    raise ValueError(f"Could not determine file type for {file_path}")
        else:
            # Use file extension as fallback
            ext = file_path.suffix.lower().lstrip('.')
            if ext in self.supported_formats:
                return ext
            else:
                raise ValueError(f"Could not determine file type for {file_path}")
    
    def _ingest_csv(self, file_path: Path) -> Dict[str, Any]:
        """Ingest CSV file."""
        try:
            # Try different encodings
            encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
            df = None
            
            for encoding in encodings:
                try:
                    df = pd.read_csv(file_path, encoding=encoding)
                    break
                except UnicodeDecodeError:
                    continue
            
            if df is None:
                raise ValueError("Could not read CSV with any supported encoding")
            
            return {
                "tables": {"main": df},
                "metadata": {
                    "file_type": "csv",
                    "file_path": str(file_path),
                    "shape": df.shape,
                    "columns": list(df.columns)
                }
            }
            
        except Exception as e:
            logger.error(f"Error reading CSV {file_path}: {str(e)}")
            raise
    
    def _ingest_excel(self, file_path: Path) -> Dict[str, Any]:
        """Ingest Excel file."""
        try:
            # Read all sheets
            excel_file = pd.ExcelFile(file_path)
            tables = {}
            
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(file_path, sheet_name=sheet_name)
                tables[sheet_name] = df
            
            return {
                "tables": tables,
                "metadata": {
                    "file_type": "xlsx",
                    "file_path": str(file_path),
                    "sheets": list(tables.keys()),
                    "shapes": {name: df.shape for name, df in tables.items()}
                }
            }
            
        except Exception as e:
            logger.error(f"Error reading Excel {file_path}: {str(e)}")
            raise
    
    def _ingest_json(self, file_path: Path) -> Dict[str, Any]:
        """Ingest JSON file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Convert to DataFrame if it's a list of records
            if isinstance(data, list):
                df = pd.DataFrame(data)
                tables = {"main": df}
            elif isinstance(data, dict):
                tables = {}
                for key, value in data.items():
                    if isinstance(value, list):
                        tables[key] = pd.DataFrame(value)
                    else:
                        tables[key] = pd.Series([value]).to_frame()
            else:
                raise ValueError("JSON structure not supported")
            
            return {
                "tables": tables,
                "metadata": {
                    "file_type": "json",
                    "file_path": str(file_path),
                    "structure": type(data).__name__
                }
            }
            
        except Exception as e:
            logger.error(f"Error reading JSON {file_path}: {str(e)}")
            raise
    
    def _ingest_pdf(self, file_path: Path) -> Dict[str, Any]:
        """Ingest PDF file (basic table extraction)."""
        try:
            import PyPDF2
            import re
            
            tables = {}
            text_content = []
            
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page_num, page in enumerate(pdf_reader.pages):
                    text = page.extract_text()
                    text_content.append(text)
            
            # Basic table extraction (this is simplified - in production, use tabula-py or camelot)
            full_text = '\n'.join(text_content)
            
            # Look for tabular patterns
            lines = full_text.split('\n')
            table_data = []
            
            for line in lines:
                # Simple heuristic: lines with multiple numbers or currency symbols
                if re.search(r'[\d,]+\.?\d*', line) and len(line.split()) > 2:
                    table_data.append(line.split())
            
            if table_data:
                # Convert to DataFrame
                max_cols = max(len(row) for row in table_data)
                padded_data = [row + [''] * (max_cols - len(row)) for row in table_data]
                df = pd.DataFrame(padded_data)
                tables["extracted_table"] = df
            
            return {
                "tables": tables,
                "metadata": {
                    "file_type": "pdf",
                    "file_path": str(file_path),
                    "pages": len(pdf_reader.pages),
                    "extraction_method": "basic_text"
                }
            }
            
        except Exception as e:
            logger.error(f"Error reading PDF {file_path}: {str(e)}")
            raise
    
    def _ingest_zip(self, file_path: Path) -> Dict[str, Any]:
        """Ingest ZIP file containing multiple files."""
        try:
            tables = {}
            metadata = {
                "file_type": "zip",
                "file_path": str(file_path),
                "contents": []
            }
            
            with zipfile.ZipFile(file_path, 'r') as zip_file:
                for file_info in zip_file.filelist:
                    if not file_info.is_dir():
                        # Extract and process each file
                        with zip_file.open(file_info.filename) as f:
                            content = f.read()
                            
                            # Save to temporary file and process
                            temp_path = Path(f"temp_{file_info.filename}")
                            with open(temp_path, 'wb') as temp_file:
                                temp_file.write(content)
                            
                            try:
                                file_result = self.ingest_file(str(temp_path))
                                tables.update({f"{file_info.filename}_{k}": v for k, v in file_result["tables"].items()})
                                metadata["contents"].append({
                                    "filename": file_info.filename,
                                    "size": file_info.file_size
                                })
                            finally:
                                if temp_path.exists():
                                    temp_path.unlink()
            
            return {
                "tables": tables,
                "metadata": metadata
            }
            
        except Exception as e:
            logger.error(f"Error reading ZIP {file_path}: {str(e)}")
            raise

class TableDetect:
    """Detects table schemas, data types, and structure."""
    
    def __init__(self):
        self.numeric_types = ['int64', 'float64', 'int32', 'float32']
        self.date_patterns = [
            r'\d{4}-\d{2}-\d{2}',
            r'\d{2}/\d{2}/\d{4}',
            r'\d{2}-\d{2}-\d{4}'
        ]
    
    def detect_schema(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Detect schema and data types for a DataFrame.
        
        Args:
            df: Input DataFrame
            
        Returns:
            Dictionary containing schema information
        """
        schema = {
            "columns": {},
            "shape": df.shape,
            "memory_usage": df.memory_usage(deep=True).sum(),
            "has_duplicates": df.duplicated().any(),
            "missing_values": df.isnull().sum().to_dict()
        }
        
        for col in df.columns:
            col_info = {
                "dtype": str(df[col].dtype),
                "null_count": df[col].isnull().sum(),
                "null_percentage": (df[col].isnull().sum() / len(df)) * 100,
                "unique_count": df[col].nunique(),
                "sample_values": df[col].dropna().head(3).tolist()
            }
            
            # Detect if column contains dates
            if self._is_date_column(df[col]):
                col_info["is_date"] = True
                col_info["date_format"] = self._detect_date_format(df[col])
            
            # Detect if column contains currency
            if self._is_currency_column(df[col]):
                col_info["is_currency"] = True
                col_info["currency_symbol"] = self._detect_currency_symbol(df[col])
            
            # Detect if column contains numeric data
            if self._is_numeric_column(df[col]):
                col_info["is_numeric"] = True
                col_info["numeric_stats"] = {
                    "min": df[col].min(),
                    "max": df[col].max(),
                    "mean": df[col].mean(),
                    "std": df[col].std()
                }
            
            schema["columns"][col] = col_info
        
        return schema
    
    def _is_date_column(self, series: pd.Series) -> bool:
        """Check if column contains date data."""
        if series.dtype == 'datetime64[ns]':
            return True
        
        # Check string patterns
        sample = series.dropna().head(10)
        if len(sample) == 0:
            return False
        
        for pattern in self.date_patterns:
            if sample.astype(str).str.contains(pattern, regex=True).any():
                return True
        
        return False
    
    def _detect_date_format(self, series: pd.Series) -> Optional[str]:
        """Detect the date format in a column."""
        sample = series.dropna().head(5)
        if len(sample) == 0:
            return None
        
        for pattern in self.date_patterns:
            if sample.astype(str).str.contains(pattern, regex=True).any():
                return pattern
        
        return None
    
    def _is_currency_column(self, series: pd.Series) -> bool:
        """Check if column contains currency data."""
        sample = series.dropna().head(10)
        if len(sample) == 0:
            return False
        
        # Look for currency symbols
        currency_symbols = ['$', '€', '£', '¥', '₹', '₽']
        sample_str = sample.astype(str)
        
        for symbol in currency_symbols:
            if sample_str.str.contains(symbol, regex=False).any():
                return True
        
        return False
    
    def _detect_currency_symbol(self, series: pd.Series) -> Optional[str]:
        """Detect currency symbol in a column."""
        sample = series.dropna().head(10)
        if len(sample) == 0:
            return None
        
        currency_symbols = ['$', '€', '£', '¥', '₹', '₽']
        sample_str = sample.astype(str)
        
        for symbol in currency_symbols:
            if sample_str.str.contains(symbol, regex=False).any():
                return symbol
        
        return None
    
    def _is_numeric_column(self, series: pd.Series) -> bool:
        """Check if column contains numeric data."""
        if str(series.dtype) in self.numeric_types:
            return True
        
        # Try to convert to numeric
        try:
            pd.to_numeric(series, errors='raise')
            return True
        except (ValueError, TypeError):
            return False
