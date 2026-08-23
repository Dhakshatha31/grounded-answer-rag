import sys
from Src.answer import answer_question


def run_cli():
    print("=" * 70)
    print("  Calder County Household Support Program - RAG CLI (Brite Spark 2026)  ")
    print("=" * 70)
    print("Type your policy question below. Type 'exit' or 'quit' to close the CLI.\n")

    while True:
        try:
            query = input("Question: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting. Goodbye!")
            break

        if not query:
            continue

        if query.lower() in ("exit", "quit"):
            print("Goodbye!")
            break

        # Generate answer
        result = answer_question(query)
        
        # Check if clarification is needed
        if result.startswith("Clarification Needed:"):
            print("\n" + result)
            print("-" * 50)
            print("Please provide the following date details (leave blank to skip):")
            det_date = input("Determination Date (YYYY-MM-DD): ").strip() or None
            evt_date = input("Event/Change Date (YYYY-MM-DD): ").strip() or None
            c_start = input("Claim Start Date (YYYY-MM-DD): ").strip() or None
            c_end = input("Claim End Date (YYYY-MM-DD): ").strip() or None
            
            overrides = {}
            if det_date:
                overrides["determination_date"] = det_date
            if evt_date:
                overrides["event_date"] = evt_date
            if c_start:
                overrides["claim_start"] = c_start
            if c_end:
                overrides["claim_end"] = c_end
                
            # If they provided overrides, we re-run with overrides and force requires_clarification to False
            if overrides:
                overrides["requires_clarification"] = False
                print("\nRe-evaluating question with provided dates...")
                result = answer_question(query, overrides=overrides)
            else:
                result = "I cannot answer this from the supplied Calder County policy documents."

        print("\n" + result + "\n")
        print("=" * 70)


if __name__ == "__main__":
    run_cli()
