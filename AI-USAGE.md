# AI Usage Disclosure

This project was built with the assistance of the AI Coding Assistant **Antigravity (by Google DeepMind)**.

## Scope of AI Assistance

1. **System Design & Implementation**:
   * Designed the overall project structure and modularized components (`loader.py`, `policy_rules.py`, `retriever.py`, `answer.py`, `main.py`).
   * Co-authored the temporal resolution logic to map transitional provisions (§5.1, §5.2, §5.3) programmatically to active clause text.
   * Built the lightweight TF-IDF keyword retriever and exact section-boosting logic.

2. **Grounded Generation & Date Extraction**:
   * Configured the Gemini client via the new `google-genai` Python library.
   * Leveraged Gemini's Structured Outputs (with Pydantic schemas) to extract date fields and date-sensitivity status from natural language queries.
   * Wrote system instructions to guarantee strict grounding, citation formatting, and exact refusal output when information is unsupported.

3. **Testing Suite**:
   * Authored the unit test file `Tests/test_temporal_rules.py` and `Tests/test_retrieval.py`.
   * Formulated the 10 standard test questions in `Tests/test_questions.json`.
   * Wrote the integration test runner `Tests/run_tests.py` which runs the live API checks and verifies correct answers, keywords, and citations.

4. **Documentation**:
   * Co-authored `DECISIONS.md`, `README.md`, and this file.
