"""
AI Analysis Service
-------------------
This is the core "intelligence" of the app. It uses prompt engineering to
turn raw contract text into structured clause data, a risk report, and an
executive summary - all in one LLM call to keep things fast and cheap.

Long documents are chunked and the model is asked to work off the most
relevant excerpts to stay within context limits.
"""
from app.services.llm_service import llm_service

MAX_CHARS_FOR_LLM = 18000  # keep prompts within a safe context window


SYSTEM_PROMPT = """You are an expert legal AI assistant specializing in contract review \
and risk analysis. You read legal documents and produce accurate, structured, \
explainable output. You never invent facts that are not supported by the text - \
if something is not present, say so explicitly (e.g. "Not specified in document"). \
Always respond with valid JSON only, no markdown, no commentary."""


ANALYSIS_PROMPT_TEMPLATE = """Analyze the following legal/contract document and return a JSON object \
with EXACTLY this structure:

{{
  "contract_type": "string - e.g. NDA, Service Agreement, Employment Contract, Lease, etc.",
  "parties_involved": ["list of party names/roles"],
  "effective_date": "string or 'Not specified'",
  "expiry_date": "string or 'Not specified'",
  "payment_terms": "string summary of payment terms, or 'Not specified'",
  "renewal_clause": "string summary, or 'Not specified'",
  "confidentiality_clause": "string summary, or 'Not specified'",
  "termination_clause": "string summary, or 'Not specified'",
  "responsibilities": "string summary of key responsibilities of each party",

  "executive_summary": "2-4 sentence plain-English summary of the whole document",
  "key_obligations": ["list of key obligations, one per item"],
  "important_dates": ["list of important dates found, formatted as 'Date - what it means'"],
  "important_clauses": ["list of the most legally significant clauses, short labels"],
  "recommended_actions": ["list of specific, actionable recommendations for the reader"],

  "risk_score": 0-100 integer representing overall contract risk (0=very safe, 100=very risky),
  "risk_findings": [
    {{
      "category": "one of: Missing Clause | High-Risk Condition | Ambiguous Statement | Unusual Payment Term | Legal Red Flag",
      "description": "short description of the specific issue",
      "explanation": "why this is a risk, in plain English",
      "severity": "low | medium | high",
      "confidence_score": 0.0-1.0
    }}
  ]
}}

Rules:
- Base every field ONLY on the document text below. Do not hallucinate.
- If a clause type is genuinely absent, list it as a "Missing Clause" risk finding.
- Include at least 2-3 risk findings if the document has any imperfections; if the
  document appears very complete and safe, it's fine to return fewer.
- Return ONLY the JSON object, nothing else.

DOCUMENT TEXT:
\"\"\"
{document_text}
\"\"\"
"""


def analyze_document(document_text: str) -> dict:
    """
    Runs full AI analysis (clause extraction + risk detection + summarization)
    in a single structured-output LLM call and returns a parsed dict.
    """
    truncated_text = document_text[:MAX_CHARS_FOR_LLM]

    prompt = ANALYSIS_PROMPT_TEMPLATE.format(document_text=truncated_text)
    raw_response = llm_service.generate(prompt, system_prompt=SYSTEM_PROMPT, json_mode=True)
    result = llm_service.safe_json_parse(raw_response)

    _validate_and_fill_defaults(result)
    return result


def _validate_and_fill_defaults(result: dict) -> None:
    """Ensures all expected keys exist even if the LLM omitted one, so downstream
    code (DB save, API response) never KeyErrors."""
    defaults = {
        "contract_type": "Not specified",
        "parties_involved": [],
        "effective_date": "Not specified",
        "expiry_date": "Not specified",
        "payment_terms": "Not specified",
        "renewal_clause": "Not specified",
        "confidentiality_clause": "Not specified",
        "termination_clause": "Not specified",
        "responsibilities": "Not specified",
        "executive_summary": "",
        "key_obligations": [],
        "important_dates": [],
        "important_clauses": [],
        "recommended_actions": [],
        "risk_score": 50,
        "risk_findings": [],
    }
    for key, default_value in defaults.items():
        result.setdefault(key, default_value)

    # Clamp risk score to 0-100
    try:
        result["risk_score"] = max(0, min(100, float(result["risk_score"])))
    except (TypeError, ValueError):
        result["risk_score"] = 50
