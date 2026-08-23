from pathlib import Path
import re


def load_policy(file_path):
    text = Path(file_path).read_text(encoding="utf-8")

    pattern = r"\*\*(\d+\.\d+\.\d+)\*\*\s*(.*?)(?=\n(?:##\s+\d+\.\d+.*\n)?\*\*\d+\.\d+\.\d+\*\*|\Z)"

    matches = re.findall(pattern, text, re.DOTALL)

    clauses = []

    for clause_number, content in matches:
        clauses.append({
            "id": f"§{clause_number}",
            "text": content.strip()
        })

    return clauses


def load_amendment(file_path):
    text = Path(file_path).read_text(encoding="utf-8")
    
    # Extract amendment paragraphs (1. Earnings disregard, etc.)
    pattern = r"\n(\d+)\.\s*(.*?)(?=\n\d+\.|\Z)"
    matches = re.findall(pattern, "\n" + text, re.DOTALL)
    
    paragraphs = []
    for num, content in matches:
        paragraphs.append({
            "paragraph": int(num),
            "text": content.strip()
        })
    return paragraphs


if __name__ == "__main__":
    clauses = load_policy("Data/policy-manual.md")
    print(f"Loaded {len(clauses)} clauses")

    amendments = load_amendment("Data/Amendment No. 2026-01.md")
    print(f"Loaded {len(amendments)} amendment paragraphs")
    for para in amendments:
        print(f"\nParagraph {para['paragraph']}:")
        print(para["text"][:100] + "...")