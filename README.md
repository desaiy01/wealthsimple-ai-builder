# AI-Native KYC Decision Engine

**Built for Wealthsimple AI Builder Application - Feb 2026**

## 🎯 What This Is

An **AI-native** KYC (Know Your Customer) system where:
- **Gemini analyzes applications** (not hardcoded if-then rules)
- **AI explains its reasoning** (transparent decision-making)
- **Humans approve account creation** (clear responsibility boundary)
- **PII is anonymized** (before sending to external AI)

## 🏗️ Architecture

```
Application → Security Layer → Gemini Analysis → Human Review → Decision
                ↓                     ↓                ↓
          PII Redacted        AI Reasoning      Account Creation
```

**Key Principle:** AI does cognitive work, human makes final call on irreversible actions.

## 📁 Project Structure

```
wealthsimple_ai_builder_project/
├── src/
│   ├── app.py              # Streamlit web interface
│   ├── ai_reasoning.py     # Gemini integration (AI decision engine)
│   └── security.py         # PII anonymization layer
├── data/  
│   ├── policies.json       # 16 FINTRAC policies
│   └── test_cases.json     # 7 realistic test applications
├── .env                    # Gemini API key (not committed)
├── requirements.txt        # Python dependencies
└── README.md              # This file
```

## 🚀 How to Run

### 1. Install Dependencies

```bash
cd wealthsimple_ai_builder_project
python -m venv .venv
.venv\Scripts\Activate.ps1  # Windows
pip install -r requirements.txt
```

### 2. Add Your Gemini API Key

Create `.env` file:
```
GEMINI_API_KEY=your_api_key_here
```

### 3. Launch the UI

```bash
cd src
streamlit run app.py
```

Open http://localhost:8501 in your browser.

## 🤖 How It Works

### 1. Security Layer (security.py)
- **Anonymizes PII** before sending to Gemini
  - "John Smith" → "John S***"
  - "1990-05-20" → "199X-XX-XX"
  - "123 Main St, Toronto" → "[Redacted], Toronto, [Redacted]"
- **Validates input** to prevent injection attacks
- **Sanitizes responses** to remove leaked PII
- **Logs API calls** for compliance audit

### 2. AI Decision Engine (ai_reasoning.py)
- **Calls Gemini** with application data + policies
- **AI analyzes** and recommends:
  - `AUTO_APPROVE` - All checks passed
  - `REQUEST_MORE_INFO` - Minor issues, needs clarification
  - `ESCALATE_TO_HUMAN` - Major concerns, requires specialist
- **Returns reasoning** - AI explains why it made the decision
- **Fallback to human** - If AI fails, escalate for manual review

### 3. Web Interface (app.py)
- **Select application** from test cases
- **Run AI analysis** button triggers Gemini
- **View AI reasoning** - See why AI made its decision
- **Human decision gate** - Three buttons:
  - ✅ Approve & Create Account
  - 📋 Request More Information
  - ❌ Reject Application

## 🔐 Security Features

| Feature | Implementation |
|---------|---------------|
| **PII Protection** | Anonymized before API call |
| **Input Validation** | Blocks injection attacks |
| **Response Sanitization** | Removes leaked data |
| **Audit Logging** | Tracks all decisions |
| **Fallback** | Escalates if AI fails |

## 🎓 Key Concepts for Interview

### Why AI-Native (not AI-Assisted)?

**AI-Assisted (❌ Wrong):**
- Human analyzes application
- AI explains the decision afterward
- AI is a helper tool

**AI-Native (✅ Correct):**
- AI analyzes application
- AI makes recommendation with reasoning
- Human supervises and approves account creation

### Human Boundary

**AI's Responsibility:**
- Analyze documents
- Calculate risk
- Recommend disposition
- Explain reasoning

**Human's Responsibility:**
- Final approval to create account
- Irreversible action with legal liability
- FINTRAC requires human oversight

### What Breaks at Scale?

1. **API Rate Limits** - 429 errors if too many requests
2. **Prompt Drift** - AI behavior changes over time
3. **Policy Changes** - Regulations update, prompt needs updating
4. **Cost** - Gemini API costs scale with usage
5. **Latency** - Network delays affect user experience

## 📊 Test Cases

| Name | Scenario | Expected Outcome |
|------|----------|-----------------|
| Alice Brown | Clean application | AUTO_APPROVE |
| John Smith | Borderline face match | REQUEST_MORE_INFO |
| Sarah Chen | Expired document | ESCALATE_TO_HUMAN |
| Michael Lee | Address mismatch | REQUEST_MORE_INFO |
| Emily Davis | Failed credit check | ESCALATE_TO_HUMAN |
| Robert Garcia | Low face match | ESCALATE_TO_HUMAN |
| Jennifer Taylor | Document alteration | ESCALATE_TO_HUMAN |

## 🛠️ Technologies Used

- **Python 3.9+**
- **Streamlit** - Web interface
- **Google Gemini 2.0 Flash** - AI reasoning
- **python-dotenv** - Environment management

## 📝 Code Organization

All code is **heavily commented** to explain:
- What each function does
- Why it exists
- How it works
- Examples of input/output

Open any `.py` file in `src/` to see detailed inline comments.

## 🎯 Alignment with Job Requirements

| Requirement | Implementation |
|-------------|---------------|
| "AI-native system" | ✅ Gemini makes decisions (not hardcoded rules) |
| "Hands-on AI building" | ✅ Direct Gemini API integration |
| "Modern AI tools" | ✅ Google Gemini 2.0 Flash |
| "Clear human boundaries" | ✅ Account creation requires human approval |
| "Production-ready thinking" | ✅ Security layer, error handling, audit logging |

## 📧 Questions?

This project demonstrates:
- Real AI integration (Gemini API)
- Security-conscious design (PII anonymization)
- Clear human boundaries (account creation)
- Transparent reasoning (AI explains decisions)
- Production readiness (error handling, logging)

Built for Wealthsimple AI Builder role - February 2026
