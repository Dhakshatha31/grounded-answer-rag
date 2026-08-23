# Design Decisions

This document logs key architectural decisions, assumptions, and future enhancements for the Calder County Household Support Program RAG system.

## 1. Document Architecture & separation
* **Preserving Original policy manual:** The baseline manual is kept exactly as consolidated on 31 December 2025. This prevents permanent manual overwrite, which is not how actual caseworkers operate.
* **Separation of Amendment No. 2026-01:** The amendment is loaded as a separate text file. This mimics a real-world legal environment where a consolidated policy is referenced alongside a sequence of discrete amendments with different enactment dates.

## 2. Temporal Rule Representation and Resolution
* **Dates as State Keys:** The temporal resolver in `Src/policy_rules.py` takes a specific tuple of dates (determination, change event, claim start, claim end) and The system updates the active policy context before retrieval and generation, so the LLM receives the rules applicable to the relevant dates rather than having to infer amendment applicability from raw amendment text.
* **Resolving Transitional Provisions:**
  * **§5.1 (Determination Date Basis):** Changes to earnings disregard (§6.4.1(a)), income thresholds (§6.6.1), and sanctions (§10.5.2) are resolved based on the caseworker's decision date (`determination_date`).
  * **§5.2 (Event Occurrence Basis):** Changes to reporting periods (§4.3.2 and §9.1.4) are resolved based strictly on when the change of circumstances occurred (`event_date`), regardless of determination date.
  * **§5.3 (Spanning Claim Apportionment):** For claims covering both pre- and post-March 1 periods, the active rules annotate that thresholds and disregards must be split and daily apportioned under §7.4.3.
* **Annotating active rules:** Active clauses are injected with clear metadata flags (`amended: true` or `transitional: true`) and notes stating exactly which paragraph of the amendment is in force. This guarantees that the LLM has access to legal facts and cannot hallucinate rules.

## 3. Retrieval Design
* **Lightweight TF-IDF Retriever with Section-ID Boosting:** We built a custom pure-Python retriever in `Src/retriever.py` to avoid complex databases. It combines:
  1. Standard TF-IDF word frequency ranking across active policy text.
  2. Exact Section ID Boost (+15.0 score boost) if a specific section ID (e.g. §6.4.1) is typed in the question.
  3. Forced retrieval of any section pattern explicitly requested in the query.

## 4. Assumptions
* We assume dates extracted from questions represent standard calendar Gregorian dates.
* When dates are missing on date-sensitive questions, the system prompts the user for clarification rather than guessing.

## 5. Deliberately Not Implemented
* **Persistent Database Server:** We avoided using vector databases like ChromaDB or FAISS to keep setup extremely simple, fast, and dependency-free.
* **Automatic Math Computation:** While the system correctly identifies and explains the apportionment formula and active figures, we did not write a calculator to automatically sum up claim awards, as it was outside the scope of a RAG query answering system.

## 6. What Would Be Improved with More Time
* **Clause Dependency Graph:** Build a directed graph showing how rules depend on one another (e.g., how §10.5.2 sanctions refer to §4.3.2 reporting periods).
* **Multi-amendment Support:** Generalize the `policy_rules.py` engine to load arbitrary list of amendment files and automatically parse their transitional sections (like §5.1, §5.2) using semantic parsing.
