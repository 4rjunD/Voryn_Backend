"""
Data Source Connectors for TRUE Revenue Pipeline

Implements connectors for various data sources with proper role assignments
and anti-leakage controls.
"""

from .base import BaseConnector, ConnectorResult
from .eia import EIAConnector
from .comtrade import ComtradeConnector
from .eiti import EITIConnector
from .sec_edgar import SECEdgarConnector

__all__ = [
    "BaseConnector",
    "ConnectorResult", 
    "EIAConnector",
    "ComtradeConnector",
    "EITIConnector",
    "SECEdgarConnector"
]