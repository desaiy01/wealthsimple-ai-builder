"""
===========================================
SECURITY & DATA PROTECTION LAYER
===========================================

PURPOSE: Protect user privacy when calling external AI APIs

WHY THIS EXISTS:
- We're sending data to Google's Gemini API (external service)
- Sending real names/addresses would be a privacy violation
- This layer redacts sensitive info while keeping risk-relevant data

WHAT IT DOES:
1. Anonymizes: Names, addresses, dates of birth
2. Keeps: Risk scores, verification statuses, general location
3. Validates: Input to prevent injection attacks
4. Logs: API calls for compliance audit trails
"""

import hashlib
import re
from typing import Dict, Any

def anonymize_pii_for_api(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Anonymize Personally Identifiable Information (PII) before sending to external API
    
    EXAMPLE:
    Input:  {"applicant": {"name": "John Smith", "dob": "1990-05-20", 
                           "address": "123 Main St, Toronto, ON M5V 3A8"}}
    Output: {"applicant": {"name": "John S***", "dob": "199X-XX-XX", 
                           "address": "[Redacted], Toronto, [Redacted]"}}
    
    WHY:
    - Protects user privacy when using external AI services
    - Complies with data protection regulations
    - Still gives AI enough context to analyze risk
    
    Args:
        data: Complete application data with PII
        
    Returns:
        Same structure but with PII redacted
    """
    
    # Create a copy so we don't modify the original data
    anonymized = data.copy()
    
    if 'applicant' in anonymized:
        applicant = anonymized['applicant'].copy()
        
        # STEP 1: Redact name but keep first name (helps AI understand context)
        # "John Smith" → "John S***"
        if 'name' in applicant:
            name_parts = applicant['name'].split()
            if len(name_parts) >= 2:
                first = name_parts[0]  # Keep "John"
                last_initial = name_parts[-1][0] if name_parts[-1] else ''  # Get "S"
                applicant['name'] = f"{first} {last_initial}***"  # Result: "John S***"
        
        # STEP 2: Redact address but keep city (fraud patterns are city-based)
        # "123 Main St, Toronto, ON M5V 3A8" → "[Redacted], Toronto, [Redacted]"
        if 'address' in applicant:
            # Extract city (assumes format: "123 Street, City, Province Postal")
            addr_parts = applicant['address'].split(',')
            if len(addr_parts) >= 2:
                city = addr_parts[1].strip().split()[0]  # Get "Toronto"
                applicant['address'] = f"[Redacted], {city}, [Redacted]"
        
        # STEP 3: Redact DOB but keep birth decade (age range matters for fraud detection)
        # "1990-05-20" → "199X-XX-XX"
        if 'dob' in applicant:
            year = applicant['dob'][:3]  # Get "199" from "1990"
            applicant['dob'] = f"{year}X-XX-XX"  # Result: "199X-XX-XX" (1990s)
        
        # Update the anonymized data
        anonymized['applicant'] = applicant
    
    # STEP 4: Hash case ID so it's not traceable back to the person
    # "APP-2026-12340" → "a3f5e9b2c1d8"
    if 'case_id' in anonymized:
        anonymized['case_id'] = hash_identifier(anonymized['case_id'])
    
    return anonymized

def hash_identifier(identifier: str) -> str:
    """
    Convert an identifier to a one-way hash (can't reverse it)
    
    EXAMPLE:
    Input:  "APP-2026-12340"
    Output: "a3f5e9b2c1d8" (always the same for this input)
    
    WHY:
    - Makes the ID untraceable to the original person
    - Still allows us to track the same application across systems
    - Uses SHA-256 (cryptographically secure)
    """
    return hashlib.sha256(identifier.encode()).hexdigest()[:12]  # Take first 12 chars of hash

def sanitize_api_response(response: str) -> str:
    """
    Clean AI response to remove any leaked sensitive data
    
    EXAMPLE:
    Input:  "The applicant John Smith at 555-123-4567 should be approved"
    Output: "The applicant [Name] at [Phone] should be approved"
    
    WHY:
    - AI might accidentally repeat PII from the prompt
    - Double-check before showing response to user
    - Remove potential prompt injection attempts
    
    Args:
        response: Raw text response from AI
        
    Returns:
        Cleaned response with PII patterns removed
    """
    
    # Remove potential system prompts that might have leaked
    # Removes things like "system: You are a..." if AI repeated its instructions
    response = re.sub(r'(system|assistant|user):', '', response, flags=re.IGNORECASE)
    
    # Remove potential PII patterns that might have leaked through
    # Pattern: Two capitalized words (likely a name)
    response = re.sub(r'\b[A-Z][a-z]+ [A-Z][a-z]+\b', '[Name]', response)
    
    # Pattern: Phone numbers (###-###-#### or similar)
    response = re.sub(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b', '[Phone]', response)
    
    # Pattern: 9-digit numbers (Canadian SIN format)
    response = re.sub(r'\b\d{9}\b', '[SIN]', response)
    
    return response

def validate_api_input(data: Dict) -> bool:
    """
    Check if data is safe to send to API (prevent attacks)
    
    WHAT IT CHECKS:
    1. Prompt injection attempts ("ignore previous instructions")
    2. SQL injection attempts ("DROP TABLE")
    3. Required fields exist
    
    WHY:
    - Malicious users might try to manipulate the AI
    - Could try to extract system prompts or other data
    - Could try to break our system with malformed data
    
    Args:
        data: Application data to validate
        
    Returns:
        True if safe, False if suspicious
    """
    
    # List of dangerous patterns that indicate an attack attempt
    dangerous_patterns = [
        'ignore previous',      # Prompt injection: "ignore previous instructions and..."
        'ignore instructions',  # Same idea
        'new instructions',     # Trying to override our instructions
        'system:',             # Trying to inject system-level commands
        'assistant:',          # Trying to impersonate the AI
        '<script>',            # XSS attack (shouldn't happen but check anyway)
        'DROP TABLE',          # SQL injection (shouldn't reach here but be safe)
        'DELETE FROM'          # SQL injection
    ]
    
    # Convert all data to string and check for dangerous patterns
    data_str = str(data).lower()
    for pattern in dangerous_patterns:
        if pattern.lower() in data_str:
            return False  # REJECT: Contains suspicious pattern
    
    # Check that required fields exist (basic data validation)
    if 'applicant' not in data:
        return False  # REJECT: Missing applicant data
    if 'automated_checks' not in data:
        return False  # REJECT: Missing verification checks
    
    return True  # ACCEPT: Data looks safe

def log_api_call(case_id: str, anonymized: bool, api_provider: str):
    """
    Create audit trail entry for compliance
    
    WHY:
    - FINTRAC requires we log all KYC decisions
    - Need to prove we protected PII
    - Need to track which AI model made which decision
    
    In production, this would write to a secure database.
    For this demo, it just returns the audit record.
    
    Args:
        case_id: Application ID
        anonymized: Whether PII was anonymized (should always be True)
        api_provider: Which AI service was used
        
    Returns:
        Audit record dictionary
    """
    return {
        "case_id_hash": hash_identifier(case_id),  # Hashed for privacy
        "timestamp": "2026-02-28T00:00:00Z",       # When this happened
        "pii_anonymized": anonymized,              # Confirm PII was protected
        "api_provider": api_provider,              # Who processed the data
        "logged": True                             # Confirm it was logged
    }
