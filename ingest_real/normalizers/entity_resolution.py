"""
Entity resolution utilities for company matching and normalization.
"""

from typing import List, Dict, Any, Optional, Tuple
import logging
from difflib import SequenceMatcher
import re

logger = logging.getLogger(__name__)


class EntityResolver:
    """Handles company entity resolution and matching."""
    
    def __init__(self):
        self.similarity_threshold = 0.8
        self.name_variations = {
            'ltd': 'limited',
            'inc': 'incorporated',
            'corp': 'corporation',
            'co': 'company',
            'llc': 'limited liability company',
            'plc': 'public limited company',
            'sa': 'societe anonyme',
            'bv': 'besloten vennootschap',
            'gmbh': 'gesellschaft mit beschrankter haftung'
        }
    
    def normalize_company_name(self, name: str) -> str:
        """
        Normalize company name for matching.
        
        Args:
            name: Company name to normalize
        
        Returns:
            Normalized company name
        """
        if not name:
            return ""
        
        # Convert to lowercase
        normalized = name.lower().strip()
        
        # Remove common punctuation
        normalized = re.sub(r'[^\w\s]', ' ', normalized)
        
        # Replace multiple spaces with single space
        normalized = re.sub(r'\s+', ' ', normalized)
        
        # Replace common variations
        for variation, standard in self.name_variations.items():
            normalized = normalized.replace(variation, standard)
        
        return normalized.strip()
    
    def calculate_similarity(self, name1: str, name2: str) -> float:
        """
        Calculate similarity between two company names.
        
        Args:
            name1: First company name
            name2: Second company name
        
        Returns:
            Similarity score between 0 and 1
        """
        if not name1 or not name2:
            return 0.0
        
        # Normalize both names
        norm1 = self.normalize_company_name(name1)
        norm2 = self.normalize_company_name(name2)
        
        # Calculate similarity using SequenceMatcher
        similarity = SequenceMatcher(None, norm1, norm2).ratio()
        
        return similarity
    
    def find_matching_company(self, company_name: str, 
                            company_list: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """
        Find matching company in a list of companies.
        
        Args:
            company_name: Name of company to match
            company_list: List of companies to search in
        
        Returns:
            Matching company record or None
        """
        best_match = None
        best_similarity = 0.0
        
        for company in company_list:
            similarity = self.calculate_similarity(company_name, company.get('name', ''))
            
            if similarity > best_similarity and similarity >= self.similarity_threshold:
                best_similarity = similarity
                best_match = company
        
        if best_match:
            logger.debug(f"Found match for '{company_name}': {best_match.get('name')} (similarity: {best_similarity:.2f})")
        
        return best_match
    
    def resolve_company_entities(self, companies: List[Dict[str, Any]], 
                                reference_companies: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Resolve company entities against a reference list.
        
        Args:
            companies: List of companies to resolve
            reference_companies: Reference list of companies
        
        Returns:
            List of resolved companies with additional metadata
        """
        resolved_companies = []
        
        for company in companies:
            company_name = company.get('name', '')
            
            # Find matching company in reference list
            matching_company = self.find_matching_company(company_name, reference_companies)
            
            # Create resolved company record
            resolved_company = company.copy()
            
            if matching_company:
                resolved_company['resolved'] = True
                resolved_company['reference_id'] = matching_company.get('id')
                resolved_company['similarity_score'] = self.calculate_similarity(
                    company_name, matching_company.get('name', '')
                )
                resolved_company['reference_name'] = matching_company.get('name')
            else:
                resolved_company['resolved'] = False
                resolved_company['reference_id'] = None
                resolved_company['similarity_score'] = 0.0
                resolved_company['reference_name'] = None
            
            resolved_companies.append(resolved_company)
        
        logger.info(f"Resolved {len([c for c in resolved_companies if c['resolved']])} out of {len(companies)} companies")
        return resolved_companies
    
    def deduplicate_companies(self, companies: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Remove duplicate companies based on name similarity.
        
        Args:
            companies: List of companies to deduplicate
        
        Returns:
            List of deduplicated companies
        """
        if not companies:
            return []
        
        deduplicated = []
        processed_names = set()
        
        for company in companies:
            company_name = company.get('name', '')
            normalized_name = self.normalize_company_name(company_name)
            
            # Check if we've seen a similar name before
            is_duplicate = False
            for processed_name in processed_names:
                if self.calculate_similarity(normalized_name, processed_name) >= self.similarity_threshold:
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                deduplicated.append(company)
                processed_names.add(normalized_name)
        
        logger.info(f"Deduplicated {len(companies)} -> {len(deduplicated)} companies")
        return deduplicated
    
    def extract_company_identifiers(self, company_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract and normalize company identifiers.
        
        Args:
            company_data: Company data dictionary
        
        Returns:
            Dictionary with extracted identifiers
        """
        identifiers = {}
        
        # Extract common identifier fields
        identifier_fields = [
            'tax_id', 'registration_number', 'ein', 'vat_number',
            'company_number', 'registration_id', 'business_id'
        ]
        
        for field in identifier_fields:
            if field in company_data and company_data[field]:
                identifiers[field] = str(company_data[field]).strip()
        
        # Extract country and jurisdiction
        if 'country' in company_data:
            identifiers['country'] = company_data['country'].upper()
        
        if 'jurisdiction' in company_data:
            identifiers['jurisdiction'] = company_data['jurisdiction'].upper()
        
        # Extract sector
        if 'sector' in company_data:
            identifiers['sector'] = company_data['sector']
        
        return identifiers
