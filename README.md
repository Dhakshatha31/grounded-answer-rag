# Brite Spark 2026 — Problem 1: The Grounded Answer RAG

## Key Features

- **Grounded answers:** Responses are generated only from retrieved clauses in the supplied policy documents.
- **Clause-level citations:** Answers identify the policy sections used to support the response.
- **Date-aware reasoning:** Determination dates, change-of-circumstance dates, and claim periods are handled explicitly.
- **Transitional-rule handling:** Amendment No. 2026-01 is resolved according to §§5.1, 5.2, and 5.3.
- **Date clarification:** The system asks for missing dates instead of guessing when a question is date-sensitive.
- **Unsupported-question refusal:** Questions outside the supplied Calder County policy documents receive a fixed refusal rather than an invented answer.
- **Test coverage:** Offline unit tests cover retrieval and temporal rules, while the integration suite covers representative policy questions and amendment scenarios.

---

## Architecture Diagram

```
       User Question
             │
             ▼
[ Date / Sensitivity Extraction ] (via Gemini Structured Output)
             │
             ├────────────────────────────────┐
      (Date Missing)                   (Dates Extracted)
             │                                │
             ▼                                ▼
[ Date Clarification Prompt ]       [ Temporal Resolution Engine ] (Src/policy_rules.py)
                                              │
                                              ▼
                                    [ Resolved active clauses ] 
                                              │
                                              ▼
                                    [ TF-IDF Retriever + Section-ID Boosting ] (Src/retriever.py)
                                              │
                                              ▼
                                   [ Grounded LLM Answering ] (Src/answer.py)
                                              │
                                              ▼
                                    [ Final Formatted Output ]
```

---

## Repository Structure

```
grounded-answer-rag/
│
├── Data/
│   ├── policy-manual.md            # Baseline Consolidated Manual (31 Dec 2025)
│   └── Amendment No. 2026-01.md    # Separate Amendment Text (effective 1 March 2026)
│
├── Src/
│   ├── loader.py                   # Loads baseline manual and amendment paragraphs
│   ├── policy_rules.py             # Temporal rule resolution logic (§5.1, §5.2, §5.3)
│   ├── retriever.py                # TF-IDF retriever with Section ID boosting
│   ├── answer.py                   # Date extraction, LLM grounding, and refusal logic
│   └── main.py                     # Interactive CLI with date clarification
│
├── Tests/
│   ├── test_retrieval.py           # Unit tests for the custom retriever
│   ├── test_temporal_rules.py      # Unit tests for the policy rules date resolver
│   ├── test_questions.json         # Suite of 10 standard test questions
│   └── run_tests.py                # End-to-end integration test runner
│
├── .gitignore                      # Git ignore file (ignores .env, pycache, etc.)
├── requirements.txt                # Package dependencies
├── DECISIONS.md                    # System design decisions and assumptions
└── AI-USAGE.md                     # Disclosure of AI assistance
```

---

## Setup Instructions

### Python Version
* Requires **Python 3.10** or higher.

### Installation
Clone the repository and run the following commands to install packages:

```bash
pip install -r requirements.txt
```

### Environment Variables
Create a file named `.env` in the root folder of the project containing your Gemini API key:

```env
GEMINI_API_KEY=your_actual_gemini_api_key_here
```

---

## How to Run the CLI

Start the interactive CLI:

```bash
python -m Src.main
```

### Example Question and Output

```
Question: What is the earnings disregard for a determination made on 5 March 2026?

Answer:
The earnings disregard is $175 per month.

Reason:
Under §6.4.1(a) of the Policy Manual, as amended by Amendment No. 2026-01 §1 (effective under transitional provision §5.1 for determinations made on or after 1 March 2026), the first $175 per month of household earnings from employment is disregarded.

Sources:
§6.4.1(a)
Amendment No. 2026-01 §1
Amendment No. 2026-01 §5.1
```

---

## Temporal / Amendment Handling

Different paragraphs of Amendment No. 2026-01 are resolved under different date boundaries:
* **§5.1 (Determination Date):** Disregards (§1), Thresholds (§3), and Sanctions (§4) apply if the *determination* is on or after 1 March 2026, regardless of when the event happened.
* **§5.2 (Event Date):** Changes to reporting periods (§2) apply *only* if the *change of circumstances* occurred on or after 1 March 2026.
* **§5.3 (Spanning Claim):** If a claim spans 1 March 2026, the values are split and apportioned daily based on pre- and post-amendment thresholds.

---

## Refusal Behaviour

If the question is not covered by the policy manual, the system refuses to answer and outputs:

`I cannot answer this from the supplied Calder County policy documents.`

---

## Running the Test Suite

### Unit Tests (Offline)
Run unit tests for retriever and date-aware resolution logic using `pytest`:

```bash
pytest Tests/
```

### E2E Integration Tests (Online)
Run the full suite of the 10 representative test questions (including factual questions, pre- and post-amendment questions, transitional provisions, spanning claim periods, missing dates, and unsupported questions):

```bash
python Tests/run_tests.py
```

---

## Known Limitations
* **Gemini API Rate Limits**: The integration tests may hit rate-limits on free tiers due to multiple sequential requests. The runner includes a delay and retry backoff, but concurrent runs may trigger a 429 quota warning.

---

## AI Usage Disclosure
This project was developed with the assistance of the AI Coding Assistant **Antigravity (by Google DeepMind)**. Detailed logs are available in [AI-USAGE.md](file:///C:/Users/csdha/OneDrive/Desktop/grounded-answer-rag/AI-USAGE.md).
