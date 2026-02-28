"""
==========================================
STREAMLIT WEB UI
==========================================

PURPOSE: Visual interface to demonstrate AI-native KYC system

WHAT THIS FILE DOES:
1. Creates the web interface (what you see in browser)
2. Lets you select test applications
3. Calls the AI engine (ai_reasoning.py)
4. Shows AI's reasoning prominently
5. Displays the human decision gate

HOW TO RUN:
cd src
streamlit run app.py

Then open http://localhost:8501 in browser

KEY UI ELEMENTS:
- Dropdown to select application
- Button to trigger AI analysis
- AI reasoning display (the main value!)
- Automated checks visualization
- Human decision buttons (Approve/Request/Reject)
"""

import streamlit as st
from ai_reasoning import run_kyc_decision_engine, load_policies, load_test_cases


@st.cache_data(show_spinner=False)
def get_test_cases_cached():
    """Cache test cases so Streamlit reruns don't re-read disk every time."""
    return load_test_cases()


@st.cache_data(show_spinner=False)
def get_policies_cached():
    """Cache policies so Streamlit reruns are faster and deterministic."""
    return load_policies()


# ============================================
# PAGE CONFIGURATION
# ============================================
st.set_page_config(
    page_title="AI-Native KYC Engine",
    page_icon="🔐",
    layout="wide",  # Use full width of browser
    initial_sidebar_state="expanded"
)

# ============================================
# CUSTOM CSS STYLING
# ============================================
# This makes the UI look professional instead of default Streamlit
st.markdown("""
<style>
    /* Main background */
    .main {
        background-color: #f8f9fa;  /* Light gray background */
    }
    
    /* Headers */
    h1 {
        color: #1a1a1a;
        font-weight: 600;
        padding-bottom: 20px;
        border-bottom: 2px solid #4CAF50;  /* Green underline */
    }
    
    h2 {
        color: #2c3e50;
        font-weight: 500;
        margin-top: 30px;
    }
    
    h3 {
        color: #34495e;
        font-weight: 500;
    }
    
    /* Alert boxes */
    .stAlert {
        border-radius: 10px;
        border-left: 4px solid #4CAF50;
    }
    
    /* Buttons */
    .stButton>button {
        background-color: #4CAF50;  /* Green */
        color: white;
        border-radius: 8px;
        padding: 12px 24px;
        font-weight: 500;
        border: none;
        transition: all 0.3s;
    }
    
    .stButton>button:hover {
        background-color: #45a049;  /* Darker green on hover */
        box-shadow: 0 4px 8px rgba(0,0,0,0.1);
    }
    
    /* Metric cards */
    [data-testid="stMetricValue"] {
        font-size: 28px;
        font-weight: 600;
    }
    
    /* Risk badge styling - colored pills */
    .risk-low {
        background-color: #d4edda;  /* Light green */
        color: #155724;             /* Dark green text */
        padding: 6px 12px;
        border-radius: 20px;        /* Rounded pill shape */
        font-weight: 500;
    }
    
    .risk-medium {
        background-color: #fff3cd;  /* Light yellow */
        color: #856404;             /* Brown text */
        padding: 6px 12px;
        border-radius: 20px;
        font-weight: 500;
    }
    
    .risk-high {
        background-color: #f8d7da;  /* Light red */
        color: #721c24;             /* Dark red text */
        padding: 6px 12px;
        border-radius: 20px;
        font-weight: 500;
    }
</style>
""", unsafe_allow_html=True)

def get_risk_badge(risk_level):
    """
    Generate colored HTML badge for risk level
    
    LOW → Green pill
    MEDIUM → Yellow pill
    HIGH → Red pill
    """
    if risk_level == "LOW":
        return '<span class="risk-low">🟢 LOW RISK</span>'
    elif risk_level in ["MEDIUM", "MEDIUM_LOW", "MEDIUM_HIGH"]:
        return '<span class="risk-medium">🟡 MEDIUM RISK</span>'
    else:
        return '<span class="risk-high">🔴 HIGH RISK</span>'

def get_disposition_emoji(disposition):
    """Get emoji icon for disposition type"""
    if disposition == "AUTO_APPROVE":
        return "✅"
    elif disposition == "REQUEST_MORE_INFO":
        return "📋"
    else:
        return "⚠️"

def main():
    """
    Main function that builds the entire UI
    
    STRUCTURE:
    1. Header
    2. Sidebar (system info)
    3. Application selector
    4. AI Analysis button
    5. Results display (if AI has run)
    6. Human decision gate
    """
    
    # =============================================
    # HEADER
    # =============================================
    st.title("🔐 AI-Native KYC Decision Engine")
    st.markdown("**Powered by Google Gemini** | Secure, Transparent, AI-Driven Compliance")
    st.markdown("---")
    
    # =============================================
    # SIDEBAR - System Information
    # =============================================
    with st.sidebar:
        st.header("📊 System Information")
        st.info("""
        **AI-Native System**
        
        ✓ Real-time AI analysis  
        ✓ PII anonymization  
        ✓ Audit trail logging  
        ✓ Human decision gate
        """)
        
        st.markdown("---")
        
        st.header("🛡️ Security Features")
        st.success("""
        **Data Protection:**
        - PII redacted before API calls
        - Input validation
        - Response sanitization
        - Secure audit logging
        """)
        
        st.markdown("---")
        
        # This is the key message for the job application!
        st.caption("**Critical Human Boundary:**\nAccount creation requires human approval")
    
    # =============================================
    # LOAD DATA
    # =============================================
    # Use cached loaders to avoid repeated disk IO on every rerun.
    test_cases = get_test_cases_cached()
    policies = get_policies_cached()
    
    # =============================================
    # APPLICATION SELECTOR
    # =============================================
    col1, col2 = st.columns([2, 1])  # Split screen into 2 columns (2:1 ratio)
    
    with col1:
        st.subheader("📋 Select Application to Review")
        
        # Create dropdown with applicant names
        # "Alice Brown (APP-2026-12340)" → Mapped to full application data
        case_options = {f"{tc['applicant']['name']} ({tc['case_id']})": tc for tc in test_cases}
        selected_case_key = st.selectbox(
            "Choose an application:",
            options=list(case_options.keys()),
            label_visibility="collapsed"
        )
        selected_case = case_options[selected_case_key]  # Get the full application data
    
    with col2:
        st.subheader("👤 Applicant Info")
        # Extract city from address safely
        address = selected_case['applicant']['address']
        city = address.split(',')[1] if ',' in address else 'N/A'
        
        st.markdown(f"""
        **Name:** {selected_case['applicant']['name']}  
        **DOB:** {selected_case['applicant']['dob']}  
        **Location:** {city}
        """)
    
    st.markdown("---")
    
    # =============================================
    # AI ANALYSIS BUTTON
    # =============================================
    if st.button("🚀 Run AI Analysis", use_container_width=True, type="primary"):
        # Show loading spinner while AI is thinking
        with st.spinner("🤖 AI is analyzing the application..."):
            # THIS IS WHERE THE MAGIC HAPPENS!
            # Call the AI engine to analyze this application
            decision = run_kyc_decision_engine(selected_case, policies)
            
            # Store result in session state so it persists
            st.session_state['decision'] = decision
    
    # =============================================
    # DISPLAY RESULTS (if AI has run)
    # =============================================
    if 'decision' in st.session_state:
        decision = st.session_state['decision']
        
        st.markdown("---")
        
        # -----------------------------------------
        # AI DECISION SUMMARY (Key Metrics)
        # -----------------------------------------
        st.subheader("🤖 AI Decision Summary")
        
        # Show 3 key metrics side by side
        col1, col2, col3 = st.columns(3)
        
        with col1:
            disposition = decision.get('disposition', 'REQUIRES_REVIEW')
            st.metric(
                "Disposition",
                f"{get_disposition_emoji(disposition)} {disposition.replace('_', ' ')}"
            )
        
        with col2:
            risk_level = decision.get('risk_level', 'UNKNOWN')
            risk_badge = get_risk_badge(risk_level)
            st.markdown(f"**Risk Level**")
            st.markdown(risk_badge, unsafe_allow_html=True)
        
        with col3:
            confidence = decision.get('confidence', 'N/A')
            st.metric("AI Confidence", f"{confidence}%")
        
        st.markdown("---")
        
        # -----------------------------------------
        # AI REASONING (THE MOST IMPORTANT PART!)
        # -----------------------------------------
        # This shows WHY the AI made its decision
        # This is what demonstrates "hands-on AI building"
        st.subheader("💡 AI Analysis & Reasoning")
        
        with st.expander("**Read Full AI Analysis**", expanded=True):
            reasoning = decision.get('reasoning') or decision.get('ai_analysis') or 'Analysis in progress...'
            st.markdown(f"**Reasoning:**\n\n{reasoning}")
            
            st.markdown("\n**Key Concerns:**")
            concerns = decision.get('key_concerns', 'None identified')
            st.info(concerns)
            
            st.markdown("\n**Recommended Action:**")
            action = decision.get('recommended_action', 'Review required')
            st.success(action)
        
        # -----------------------------------------
        # AUTOMATED CHECKS
        # -----------------------------------------
        st.markdown("---")
        st.subheader("✅ Automated Verification Checks")
        
        checks = decision.get('automated_checks', {})
        check_cols = st.columns(3)  # 3 columns for checks
        
        # Display each check with appropriate visualization
        for i, (check_name, check_value) in enumerate(checks.items()):
            col = check_cols[i % 3]  # Cycle through columns
            
            with col:
                # Format check name: "face_match_score" → "Face Match Score"
                formatted_name = check_name.replace('_', ' ').title()
                
                # Show different visualization based on value type
                if isinstance(check_value, (int, float)):
                    # Numeric score → Show progress bar
                    status = "✅" if check_value > 80 else ("⚠️" if check_value > 60 else "❌")
                    st.markdown(f"**{formatted_name}**")
                    st.progress(check_value / 100)
                    st.caption(f"{check_value}%")
                else:
                    # Text status → Show check/cross
                    status = "✅" if check_value == "PASS" or check_value == "CLEAR" else "❌"
                    st.markdown(f"{status} **{formatted_name}**")
                    st.caption(f"{check_value}")
        
        # -----------------------------------------
        # HUMAN DECISION GATE (Critical!)
        # -----------------------------------------
        st.markdown("---")
        st.subheader("👨‍💼 Human Decision Gate")
        
        # This warning explains the boundary between AI and human responsibility
        st.warning("""
        **⚠️ Critical Boundary: Human Approval Required**
        
        The AI has analyzed the application and provided a recommendation. However, the final decision 
        to **create an account** (an irreversible action with regulatory implications) must be made by a human.
        
        **Why humans decide:**
        - Regulatory liability ($10M+ fines for errors)
        - Irreversible actions require human judgment
        - FINTRAC requires documented human oversight
        """)
        
        # Three action buttons for human decision
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("✅ Approve & Create Account", use_container_width=True):
                st.success("✅ Application approved! Account creation initiated.")
                st.balloons()  # Celebration animation
        
        with col2:
            if st.button("📋 Request More Information", use_container_width=True):
                st.info("📋 Request sent to applicant for additional documentation.")
        
        with col3:
            if st.button("❌ Reject Application", use_container_width=True):
                st.error("❌ Application rejected. Notification sent to applicant.")
        
        # -----------------------------------------
        # SECURITY & AUDIT TRAIL
        # -----------------------------------------
        st.markdown("---")
        with st.expander("🔒 Security & Audit Trail"):
            # Show audit information (for compliance)
            st.json({
                "case_id_hash": decision.get('case_id', 'N/A')[:12],
                "timestamp": decision.get('timestamp', 'N/A'),
                "pii_anonymized": True,
                "api_provider": "Google Gemini",
                "model": "gemini-2.0-flash",
                "human_reviewed": False,
                "audit_logged": True
            })
    
    # =============================================
    # FOOTER
    # =============================================
    st.markdown("---")
    st.caption("Built for Wealthsimple AI Builder Application | Feb 2026")

# =============================================
# RUN THE APP
# =============================================
if __name__ == "__main__":
    main()
