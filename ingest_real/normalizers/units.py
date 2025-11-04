"""
Unit conversion utilities.
"""

from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class UnitConverter:
    """Handles unit conversion for various measurements."""
    
    def __init__(self):
        # Define conversion factors to kilograms
        self.conversion_factors = {
            # Weight/Mass units
            'kg': 1.0,
            'g': 0.001,
            'lb': 0.453592,
            'ton': 1000.0,
            'tonne': 1000.0,
            'mt': 1000.0,  # metric ton
            'st': 907.185,  # short ton
            'lt': 1016.05,  # long ton
            
            # Volume units (approximate conversions for oil)
            'bbl': 136.0,  # barrel to kg (approximate for crude oil)
            'barrel': 136.0,
            'gal': 3.785,  # gallon to kg (approximate for crude oil)
            'gallon': 3.785,
            'l': 0.85,  # liter to kg (approximate for crude oil)
            'liter': 0.85,
            'm3': 850.0,  # cubic meter to kg (approximate for crude oil)
            'cubic_meter': 850.0,
            
            # Energy units (approximate for oil)
            'boe': 136.0,  # barrel of oil equivalent
            'toe': 1000.0,  # ton of oil equivalent
            'mtoe': 1000000.0,  # million tons of oil equivalent
            
            # Other units
            'piece': 1.0,  # assume 1 kg per piece
            'unit': 1.0,   # assume 1 kg per unit
            'no': 1.0,     # number (assume 1 kg per item)
            'pcs': 1.0,    # pieces (assume 1 kg per piece)
        }
    
    def convert_to_kg(self, value: float, unit: str) -> float:
        """
        Convert a value to kilograms.
        
        Args:
            value: Numeric value to convert
            unit: Source unit code
        
        Returns:
            Value converted to kilograms
        """
        if not value or value == 0:
            return 0.0
        
        unit_lower = unit.lower().strip()
        
        if unit_lower in self.conversion_factors:
            return value * self.conversion_factors[unit_lower]
        
        # Try to handle common variations
        unit_variations = {
            'barrels': 'bbl',
            'gallons': 'gal',
            'liters': 'l',
            'cubic_meters': 'm3',
            'tons': 'ton',
            'tonnes': 'tonne',
            'metric_tons': 'mt',
            'short_tons': 'st',
            'long_tons': 'lt',
            'pounds': 'lb',
            'pieces': 'pcs',
            'units': 'unit',
            'numbers': 'no'
        }
        
        if unit_lower in unit_variations:
            base_unit = unit_variations[unit_lower]
            return value * self.conversion_factors[base_unit]
        
        # If unit not recognized, log warning and return original value
        logger.warning(f"Unknown unit: {unit}, returning original value")
        return value
    
    def convert_from_kg(self, value_kg: float, target_unit: str) -> float:
        """
        Convert a value from kilograms to target unit.
        
        Args:
            value_kg: Value in kilograms
            target_unit: Target unit code
        
        Returns:
            Value converted to target unit
        """
        if not value_kg or value_kg == 0:
            return 0.0
        
        unit_lower = target_unit.lower().strip()
        
        if unit_lower in self.conversion_factors:
            factor = self.conversion_factors[unit_lower]
            if factor > 0:
                return value_kg / factor
        
        # If unit not recognized, log warning and return original value
        logger.warning(f"Unknown target unit: {target_unit}, returning original value")
        return value_kg
    
    def get_supported_units(self) -> list:
        """Get list of supported unit codes."""
        return list(self.conversion_factors.keys())
    
    def normalize_unit(self, unit: str) -> str:
        """
        Normalize unit string to standard form.
        
        Args:
            unit: Unit string to normalize
        
        Returns:
            Normalized unit string
        """
        unit_lower = unit.lower().strip()
        
        # Handle common variations
        unit_mapping = {
            'barrels': 'bbl',
            'barrel': 'bbl',
            'gallons': 'gal',
            'gallon': 'gal',
            'liters': 'l',
            'liter': 'l',
            'cubic_meters': 'm3',
            'cubic_meter': 'm3',
            'tons': 'ton',
            'tonnes': 'tonne',
            'metric_tons': 'mt',
            'metric_ton': 'mt',
            'short_tons': 'st',
            'short_ton': 'st',
            'long_tons': 'lt',
            'long_ton': 'lt',
            'pounds': 'lb',
            'pound': 'lb',
            'pieces': 'pcs',
            'piece': 'pcs',
            'units': 'unit',
            'unit': 'unit',
            'numbers': 'no',
            'number': 'no'
        }
        
        if unit_lower in unit_mapping:
            return unit_mapping[unit_lower]
        
        return unit_lower
    
    def is_weight_unit(self, unit: str) -> bool:
        """Check if unit is a weight/mass unit."""
        unit_lower = unit.lower().strip()
        weight_units = {
            'kg', 'g', 'lb', 'ton', 'tonne', 'mt', 'st', 'lt'
        }
        return unit_lower in weight_units
    
    def is_volume_unit(self, unit: str) -> bool:
        """Check if unit is a volume unit."""
        unit_lower = unit.lower().strip()
        volume_units = {
            'bbl', 'barrel', 'gal', 'gallon', 'l', 'liter', 'm3', 'cubic_meter'
        }
        return unit_lower in volume_units
    
    def is_energy_unit(self, unit: str) -> bool:
        """Check if unit is an energy unit."""
        unit_lower = unit.lower().strip()
        energy_units = {
            'boe', 'toe', 'mtoe'
        }
        return unit_lower in energy_units
