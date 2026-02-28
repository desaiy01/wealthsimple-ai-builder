"""
==========================================
AI-NATIVE KYC DECISION ENGINE
==========================================

CORE IDEA: Let AI make the decisions, not hardcoded rules

OLD APPROACH (What we DON'T do):
if face_match < 60:
    risk_score += 35
if document == "expired":
    risk_score += 50
if risk_score > 65:
    decision = "REJECT"

NEW APPROACH (What we DO):
- Send application data to Gemini
- Gemini analyzes everything and explains why
- Human reviews AI's recommendation
- Human makes final account creation decision

WHY THIS MATTERS FOR THE JOB:
- Job requires "AI-native system"
- Not "AI-assisted" (AI helps human)
- AI does the work, human supervises

FLOW:
1. Application comes in
2. Security layer anonymizes PII
3. Gemini analyzes and recommends
4. Human sees AI reasoning
5. Human decides whether to create account
"""

import os
from typing import Dict, List
import json
import re
from google import genai  # New Google GenAI SDK
from dotenv import load_dotenv
try:
    from .security import (
        anonymize_pii_for_api,
        validate_api_input,
        sanitize_api_response,
        log_api_call
    )
except ImportError:
    from security import (
        anonymize_pii_for_api,
        validate_api_input,
        sanitize_api_response,
        log_api_call
    )

# Load environment variables (API key from .env file)
load_dotenv()

# Configure Gemini API
client = genai.Client(api_key=os.getenv('GEMINI_API_KEY'))
MODEL_NAME = 'gemini-2.0-flash'  # Stable Gemini 2.0 Flash model

def run_kyc_decision_engine(application_data: Dict, policies: List[Dict]) -> Dict:
    """
    MAIN ENTRY POINT for the AI decision engine
    
    This is the function that app.py calls when you click "Run AI Analysis"
    
    WHAT HAPPENS:
    1. Validate input (check for suspicious data)
    2. Anonymize PII (protect privacy)
    3. Send to Gemini for analysis
   4. Return AI's recommendation + reasoning
    
    Args:
        application_data: The KYC application (name, DOB, verification checks, etc.)
        policies: FINTRAC policies for context (what rules to follow)
        
    Returns:
        Dictionary with:
        - disposition: AUTO_APPROVE / REQUEST_MORE_INFO / ESCALATE_TO_HUMAN
        - risk_level: LOW / MEDIUM / HIGH
        - reasoning: Why AI made this decision
        - confidence: How sure AI is (0-100%)
    """
    
    # STEP 1: Security validation
    # Check if data contains injection attacks or missing required fields
    if not validate_api_input(application_data):
        return {
            "error": "Invalid input data or potential security issue detected",
            "status": "REJECTED"
        }
    
    # STEP 2: Anonymize PII before sending to Google
    # "John Smith, 123 Main St" → "John S***, [Redacted], Toronto"
    anonymized_data = anonymize_pii_for_api(application_data)
    
    # STEP 3: Log this API call for compliance audit
    log_api_call(
        case_id=application_data.get('case_id', 'unknown'),
        anonymized=True,
        api_provider="Google Gemini"
    )
    
    # STEP 4: Get AI decision from Gemini (this is where the magic happens!)
    decision = generate_ai_decision(anonymized_data, policies)
    
    # STEP 5: Add back original case ID and name for display
    decision['case_id'] = application_data.get('case_id')
    decision['applicant_name'] = application_data['applicant']['name']
    
    return decision

def generate_ai_decision(application_data: Dict, policies: List[Dict]) -> Dict:
    """
    Call Gemini to analyze the application and make a recommendation
    
    THIS IS THE CORE AI INTEGRATION
    - We're not using if-then rules
    - We're literally asking AI to reason about the application
    - AI returns its analysis in natural language
    - We parse it into structured data
    
    HUMAN BOUNDARY:
    - AI recommends: "APPROVE" or "REJECT" or "REQUEST_MORE_INFO"
    - Human decides: Whether to actually create the account
    - Why? Account creation is irreversible and has legal liability
    
    Args:
        application_data: Anonymized application data
        policies: FINTRAC policies for AI to consider
        
    Returns:
        Structured decision with AI's reasoning
    """
    
    # Build the prompt (instructions for AI)
    prompt = build_kyc_analysis_prompt(application_data, policies)
    
    try:
        # CALL GEMINI API
        # This sends our prompt to Google's servers
        # Gemini analyzes it and returns text response
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt
        )
        ai_analysis = response.text
        
        # Security check: sanitize response before using it
        ai_analysis = sanitize_api_response(ai_analysis)
        
        # Parse AI's text response into structured data
        # "RISK: LOW\nDISPOSITION: AUTO_APPROVE..." → {"risk_level": "LOW", ...}
        decision = parse_ai_response(ai_analysis, application_data)
        
        return decision
        
    except Exception as e:
        # FALLBACK: If AI fails, escalate to human review
        # This happens if:
        # - API is down
        # - Rate limit exceeded
        # - Network error
        # - Invalid response
        return {
            "disposition": "ESCALATE_TO_HUMAN",
            "ai_analysis": f"AI system unavailable. Error: {str(e)}",
            "recommendation": "Manual review required - AI analysis failed",
            "risk_level": "UNKNOWN",
            "confidence": 0,
            "requires_human_decision": True,
            "error": True
        }

def build_kyc_analysis_prompt(application_data: Dict, policies: List[Dict]) -> str:
    """
    Build the prompt (instructions) for Gemini
    
    PROMPT ENGINEERING:
    - Give AI the applicant data
    - Give AI the regulatory policies to follow
    - Tell AI what format to respond in
    - Ask AI to explain its reasoning
    
    This is like giving a junior analyst:
    - The application file
    - The policy manual
    - A report template
    - Instructions to explain their thinking
    
    Args:
        application_data: The anonymized application
        policies: FINTRAC policies
        
    Returns:
        String prompt for Gemini
    """
    
    applicant = application_data.get('applicant', {})
    checks = application_data.get('automated_checks', {})
    
    # Select relevant policies for context (keep prompt manageable)
    policy_context = "\n".join([
        f"- {p['id']}: {p['rule']}" 
        for p in policies[:8]  # Only include first 8 to avoid prompt being too long
    ])
    
    # Build the prompt (this is what we send to AI)
    prompt = f"""You are a KYC (Know Your Customer) compliance analyst for a Canadian fintech company.

APPLICANT INFORMATION:
- Name: {applicant.get('name', 'Unknown')}
- DOB: {applicant.get('dob', 'Unknown')}
- Address: {applicant.get('address', 'Unknown')}

AUTOMATED VERIFICATION CHECKS:
{json.dumps(checks, indent=2)}

REGULATORY POLICIES (FINTRAC):
{policy_context}

YOUR TASK:
Analyze this KYC application and provide:

1. RISK ASSESSMENT (LOW/MEDIUM/HIGH)
2. DISPOSITION RECOMMENDATION:
   - AUTO_APPROVE: All checks passed, low risk, can proceed
   - REQUEST_MORE_INFO: Minor issues, need clarification/resubmission
   - ESCALATE_TO_HUMAN: Major issues, requires human specialist review
3. DETAILED REASONING: Explain your analysis
4. KEY CONCERNS: List specific issues (if any)
5. SUGGESTED ACTION: What should happen next

RESPOND IN THIS EXACT FORMAT:
RISK: [LOW/MEDIUM/HIGH]
DISPOSITION: [AUTO_APPROVE/REQUEST_MORE_INFO/ESCALATE_TO_HUMAN]
CONFIDENCE: [0-100]%
REASONING: [Your detailed analysis]
KEY_CONCERNS: [List any concerns, or "None"]
SUGGESTED_ACTION: [Specific next step]

Be thorough but concise. Reference specific policies when relevant."""

    return prompt

def parse_ai_response(ai_text: str, application_data: Dict) -> Dict:
    """
    Parse Gemini's text response into structured data
    
    AI returns text like:
    "RISK: LOW
     DISPOSITION: AUTO_APPROVE
     CONFIDENCE: 95%
     REASONING: The applicant passed all checks..."
    
    We need to extract this into:
    {
        "risk_level": "LOW",
        "disposition": "AUTO_APPROVE",
        "confidence": 95,
        "reasoning": "The applicant passed all checks..."
    }
    
    Args:
        ai_text: Raw text response from Gemini
        application_data: Original application data
        
    Returns:
        Structured decision dictionary
    """
    
    # Extract each field from the text
    risk_level = extract_field(ai_text, "RISK:", ["LOW", "MEDIUM", "HIGH"])
    disposition = extract_field(ai_text, "DISPOSITION:", ["AUTO_APPROVE", "REQUEST_MORE_INFO", "ESCALATE_TO_HUMAN"])
    confidence_str = extract_field(ai_text, "CONFIDENCE:", [])
    reasoning = extract_multiline(ai_text, "REASONING:")
    concerns = extract_multiline(ai_text, "KEY_CONCERNS:")
    action = extract_multiline(ai_text, "SUGGESTED_ACTION:")
    
    # Parse confidence percentage from text "95%" → 95
    try:
        confidence = int(''.join(filter(str.isdigit, confidence_str))) if confidence_str else 75
    except:
        confidence = 75  # Default if parsing fails
    
    # Build structured decision object
    decision = {
        "disposition": disposition or "ESCALATE_TO_HUMAN",  # Default to safe option
        "risk_level": risk_level or "MEDIUM",
        "confidence": confidence,
        "ai_analysis": ai_text,  # Keep full AI response for transparency
        "reasoning": reasoning or "See AI analysis",
        "key_concerns": concerns or "None identified",
        "recommended_action": action or "Review required",
        "requires_human_decision": disposition in ["ESCALATE_TO_HUMAN", "REQUEST_MORE_INFO"],
        "automated_checks": application_data.get('automated_checks', {}),
        "timestamp": "2026-02-28T00:00:00Z"
    }
    
    return decision

def extract_field(text: str, field_name: str, valid_values: List[str]) -> str:
    """
    Extract a single field value from AI response
    
    EXAMPLE:
    Text: "RISK: LOW\nDISPOSITION: AUTO_APPROVE..."
    Field: "RISK:"
    Returns: "LOW"
    
    Args:
        text: AI response text
        field_name: What field to look for ("RISK:", "DISPOSITION:", etc.)
        valid_values: List of valid values to check against
        
    Returns:
        The extracted value or empty string
    """
    # Use regex to find the field (case-insensitive)
    pattern = f"{field_name}\\s*(.+?)(?:\\n|$)"
    match = re.search(pattern, text, re.IGNORECASE)
    
    if match:
        value = match.group(1).strip()
        
        # Validate against known values if provided
        if valid_values:
            for valid in valid_values:
                if valid in value.upper():
                    return valid
        return value
    
    return ""

def extract_multiline(text: str, field_name: str) -> str:
    """
    Extract multiline field value from AI response
    
    EXAMPLE:
    Text: "REASONING: The applicant passed all\nchecks and has..."
    Field: "REASONING:"
    Returns: "The applicant passed all\nchecks and has..."
    
    Args:
        text: AI response text
        field_name: What field to look for
        
    Returns:
        Multi-line extracted value
    """
    # Use regex to capture everything until next field or end
    pattern = f"{field_name}\\s*(.+?)(?=\\n[A-Z_]+:|$)"
    match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
    
    if match:
        return match.group(1).strip()
    
    return ""

def load_policies():
    """
    Load FINTRAC policies from JSON file
    
    These are the regulatory rules that AI uses for context
    Example policies:
    - "KYC-GOV-001: Government-issued ID must be verified"
    - "RISK-SCORE-001: Face match below 80% requires manual review"
    
    Returns:
        List of policy dictionaries
    """
    from pathlib import Path
    data_path = Path(__file__).parent.parent / "data" / "policies.json"
    with open(data_path, 'r') as f:
        data = json.load(f)
    return data['policies']

def load_test_cases():
    """
    Load test KYC applications from JSON file
    
    These are realistic test scenarios:
    - Alice Brown: Clean application (should approve)
    - John Smith: Borderline case (might need more info)
    - Sarah Chen: Expired document (should escalate)
    
    Returns:
        List of test application dictionaries
    """
    from pathlib import Path
    data_path = Path(__file__).parent.parent / "data" / "test_cases.json"
    with open(data_path, 'r') as f:
        data = json.load(f)
    return data['test_cases']
