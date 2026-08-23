import json
import sys
import time
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from Src.answer import answer_question


def run_integration_tests():
    project_dir = Path(__file__).parent.parent
    test_json_path = project_dir / "Tests" / "test_questions.json"
    
    with open(test_json_path, "r", encoding="utf-8") as f:
        tests = json.load(f)
        
    passed_count = 0
    total_count = len(tests)
    
    print("=" * 80)
    print("RUNNING BRITE SPARK 2026 RAG SYSTEM INTEGRATION TESTS")
    print("=" * 80)
    
    for test in tests:
        test_id = test["id"]
        question = test["question"]
        overrides = test["overrides"]
        expected_keywords = test["expected_keywords"]
        expected_sources = test["expected_sources"]
        
        print(f"\nTest #{test_id}: {question}")
        if overrides:
            print(f"  Overrides: {overrides}")
            
        # Run question
        try:
            answer = answer_question(question, overrides=overrides)
        except Exception as e:
            print(f"  Result: ERROR - {str(e)}")
            continue
            
        print(f"  Generated Answer:\n{answer}")
        
        # Check validation
        keyword_failures = []
        for kw in expected_keywords:
            if kw.lower() not in answer.lower():
                keyword_failures.append(kw)
                
        source_failures = []
        for src in expected_sources:
            if src.lower() not in answer.lower():
                source_failures.append(src)
                
        if not keyword_failures and not source_failures:
            print("  Result: PASSED")
            passed_count += 1
        else:
            print("  Result: FAILED")
            if keyword_failures:
                print(f"    Missing keywords: {keyword_failures}")
            if source_failures:
                print(f"    Missing sources: {source_failures}")
                
        print("-" * 80)
        time.sleep(3.0)
        
    print(f"\nTest Summary: {passed_count}/{total_count} passed.")
    print("=" * 80)
    
    if passed_count == total_count:
        print("ALL TESTS PASSED SUCCESSFULLY!")
        return 0
    else:
        print("SOME TESTS FAILED.")
        return 1


if __name__ == "__main__":
    sys.exit(run_integration_tests())
