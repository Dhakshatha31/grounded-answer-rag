import os
import re
import time
from pathlib import Path
from google import genai
from google.genai import types
from google.genai.errors import APIError
from pydantic import BaseModel, Field
from typing import Optional

# Import local modules
from Src.loader import load_policy, load_amendment
from Src.policy_rules import resolve_rules, parse_date
from Src.retriever import PolicyRetriever

def call_gemini_with_retry(func, *args, **kwargs):
    max_retries = 5
    delay = 2.0
    for attempt in range(max_retries):
        try:
            return func(*args, **kwargs)
        except APIError as e:
            if e.code == 429 or "quota" in str(e).lower() or "limit" in str(e).lower():
                time.sleep(delay)
                delay *= 2
                continue
            raise e
        except Exception as e:
            if "429" in str(e) or "quota" in str(e).lower() or "limit" in str(e).lower():
                time.sleep(delay)
                delay *= 2
                continue
            raise e
    # Final attempt
    return func(*args, **kwargs)

# Simple manual dotenv loader to avoid external dependencies
def load_dotenv():
    project_dir = Path(__file__).parent.parent
    env_path = project_dir / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                parts = line.split("=", 1)
                if len(parts) == 2:
                    key, val = parts[0].strip(), parts[1].strip()
                    os.environ[key] = val


# Load environment variables
load_dotenv()

# Setup Gemini Client
# If GEMINI_API_KEY is not set, we will raise a clear error later during execution
_client = None

def get_client():
    global _client
    if _client is None:
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            raise ValueError("GEMINI_API_KEY environment variable is not set. Please set it in your .env file.")
        _client = genai.Client()
    return _client


# Pydantic schema for date extraction
class ExtractedDates(BaseModel):
    determination_date: Optional[str] = Field(None, description="The date when the determination or decision was or will be made, in YYYY-MM-DD format.")
    event_date: Optional[str] = Field(None, description="The date when the change of circumstances or event occurred, in YYYY-MM-DD format.")
    claim_start: Optional[str] = Field(None, description="The start date of the claim period, in YYYY-MM-DD format.")
    claim_end: Optional[str] = Field(None, description="The end date of the claim period, in YYYY-MM-DD format.")
    is_date_sensitive: bool = Field(..., description="True if the question depends on dates due to policy changes (earnings disregard, reporting timelines, income thresholds, sanctions, etc.).")
    requires_clarification: bool = Field(..., description="True if the question is date-sensitive but the required date (e.g. determination_date, event_date, or claim_period) is missing or ambiguous in the text.")
    clarification_message: Optional[str] = Field(None, description="A message asking the user for the specific missing date if requires_clarification is True.")


def extract_dates_from_query(query: str) -> ExtractedDates:
    client = get_client()
    
    # We provide guidelines to Gemini to extract dates accurately
    system_instruction = (
        "You are an assistant that extracts dates from user questions about policy manuals. "
        "Extract the following dates in YYYY-MM-DD format:\n"
        "1. determination_date: The date a caseworker makes a decision/determination.\n"
        "2. event_date: The date a change of circumstances occurred.\n"
        "3. claim_start and claim_end: The period a claim covers.\n\n"
        "CRITICAL RULE ON DATE SENSITIVITY:\n"
        "Only the following policy areas changed in Amendment No. 2026-01 (effective 1 March 2026) and are date-sensitive:\n"
        "- Earnings disregard (§6.4.1(a))\n"
        "- Reporting timelines (§4.3.2 and §9.1.4)\n"
        "- Income thresholds (§6.6.1)\n"
        "- Sanctions (§10.5.2 and §10.5.3A)\n"
        "All other rules (e.g. general conditions, resource limits of $4,000 under §2.4.1, definitions, appeals, etc.) did NOT change and are NOT date-sensitive. "
        "If a question is about non-date-sensitive policy areas, set is_date_sensitive and requires_clarification to False.\n\n"
        "If the question is about one of the date-sensitive areas above, and the query does not specify the required date, "
        "set requires_clarification to True and specify which date (determination date, change date, or claim period) is needed in the clarification_message."
    )
    
    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        response_mime_type="application/json",
        response_schema=ExtractedDates,
        temperature=0.0
    )
    
    response = call_gemini_with_retry(
        client.models.generate_content,
        model="gemini-2.5-flash",
        contents=f"Extract dates from this query: {query}",
        config=config
    )
    
    # Parse output back to ExtractedDates Pydantic model
    return ExtractedDates.model_validate_json(response.text)


def format_context(resolved_clauses):
    context_lines = []
    for clause in resolved_clauses:
        status_info = ""
        if clause.get("amended"):
            status_info = f" [AMENDED BY {clause.get('amendment_clause')}]"
        elif clause.get("transitional"):
            status_info = " [SUBJECT TO TRANSITIONAL PROVISION]"
        context_lines.append(f"Clause {clause['id']}{status_info}:\n{clause['text']}")
    return "\n\n".join(context_lines)


def get_grounded_answer(query: str, resolved_clauses, notes=None) -> str:
    client = get_client()
    
    context = format_context(resolved_clauses)
    notes_text = "\n".join([f"- {note}" for note in notes]) if notes else "None"
    
    system_instruction = (
        "You are a strict, reliable policy advisor for the Calder County Household Support Program. "
        "Your task is to answer user questions using ONLY the provided Policy Manual context.\n\n"
        "CRITICAL RULES:\n"
        "1. Answer the question using ONLY the facts explicitly stated in the provided context. Do NOT use outside knowledge.\n"
        "2. If the answer cannot be supported by the provided context, you must refuse to answer. "
        "To refuse to answer, you MUST output EXACTLY this string and nothing else:\n"
        "I cannot answer this from the supplied Calder County policy documents.\n"
        "3. If you can answer it, you MUST format your output EXACTLY as follows:\n\n"
        "Answer:\n[Direct clear answer]\n\n"
        "Reason:\n[Short, precise explanation, referencing dates and which rules were applied based on the context]\n\n"
        "Sources:\n[Exact clause citations, e.g. §6.4.1(a), and if applicable, the relevant amendment paragraph/transitional provision]\n\n"
        "Do not deviate from this format. Do not invent citations or information not in the text."
    )
    
    prompt = (
        f"Context (resolved policy clauses for the target dates):\n{context}\n\n"
        f"Temporal Resolution Notes:\n{notes_text}\n\n"
        f"User Query: {query}\n\n"
        f"Please generate the formatted response:"
    )
    
    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=0.0
    )
    print("\n========== CONTEXT SENT TO GEMINI ==========")
    print(context)
    print("============================================\n")
    
    response = call_gemini_with_retry(
    client.models.generate_content,
    model="gemini-2.5-flash",
    contents=prompt,
    config=config
    )
    
    return response.text.strip()


def answer_question(query: str, overrides: dict = None) -> str:
    """
    Main entry point for answering a query.
    1. Extract dates.
    2. Load policies & amendment.
    3. Resolve temporal rules.
    4. Retrieve relevant clauses.
    5. Generate grounded answer.
    """
    # 1. Date extraction
    try:
        extracted = extract_dates_from_query(query)
    except Exception as e:
        # Fallback if LLM extraction fails or is offline
        extracted = ExtractedDates(
            determination_date=None,
            event_date=None,
            claim_start=None,
            claim_end=None,
            is_date_sensitive=False,
            requires_clarification=False
        )

    # Apply overrides (for testing or manual CLI input)
    if overrides:
        if "determination_date" in overrides:
            extracted.determination_date = overrides["determination_date"]
        if "event_date" in overrides:
            extracted.event_date = overrides["event_date"]
        if "claim_start" in overrides:
            extracted.claim_start = overrides["claim_start"]
        if "claim_end" in overrides:
            extracted.claim_end = overrides["claim_end"]
        if "requires_clarification" in overrides:
            extracted.requires_clarification = overrides["requires_clarification"]

    # If date-sensitive and required date is missing, return clarification request
    if extracted.requires_clarification:
        return (
            f"Clarification Needed:\n"
            f"{extracted.clarification_message or 'The question is date-sensitive, but the relevant date is missing.'}\n"
            f"Please provide the date (e.g. determination date, change date, or claim period)."
        )

    # 2. Load documents
    # Resolve project root path
    project_dir = Path(__file__).parent.parent
    policy_path = project_dir / "Data" / "policy-manual.md"
    amendment_path = project_dir / "Data" / "Amendment No. 2026-01.md"
    
    clauses = load_policy(str(policy_path))
    
    # 3. Resolve temporal rules
    resolved_clauses, notes = resolve_rules(
        clauses,
        determination_date=extracted.determination_date,
        event_date=extracted.event_date,
        claim_start=extracted.claim_start,
        claim_end=extracted.claim_end
    )
    
    # 4. Retrieval
    retriever = PolicyRetriever(resolved_clauses)
    # Retrieve top 6 clauses to ensure we capture all relevant context
    retrieved_clauses = retriever.retrieve(query, top_n=6)
    
    # Ensure any explicitly mentioned sections are retrieved (force include)
    mentioned_sections = re.findall(r"§\d+(?:\.\d+)*(?:[a-zA-Z])?", query)
    for sect in mentioned_sections:
        # Check if already retrieved
        if not any(c["id"] == sect for c in retrieved_clauses):
            # Find in all resolved clauses
            for rc in resolved_clauses:
                if rc["id"] == sect:
                    retrieved_clauses.append(rc)
                    break
                    
    # 5. LLM Answer generation
    answer = get_grounded_answer(query, retrieved_clauses, notes)
    
    # Strict fallback check: if LLM states it cannot answer or is missing Answer structure
    refusal_lower = answer.lower()
    if "cannot answer" in refusal_lower or "unsupported" in refusal_lower or "i cannot answer this from the supplied calder county policy documents" in refusal_lower:
        return "I cannot answer this from the supplied Calder County policy documents."
        
    return answer
