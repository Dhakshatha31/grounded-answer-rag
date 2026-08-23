import re
import math


class PolicyRetriever:
    def __init__(self, clauses):
        self.clauses = clauses
        self.vocabulary = set()
        self.doc_token_counts = []
        self.df = {}
        self.idf = {}
        self.build_index()

    def tokenize(self, text):
        text = text.lower()
        return re.findall(
            r"\b[a-z0-9]+(?:\.[a-z0-9]+)*\b|§\d+(?:\.\d+)*",
            text
        )

    def build_index(self):
        for clause in self.clauses:
            combined_text = f"{clause['id']} {clause['text']}"
            tokens = self.tokenize(combined_text)

            token_counts = {}
            for token in tokens:
                token_counts[token] = token_counts.get(token, 0) + 1
                self.vocabulary.add(token)

            self.doc_token_counts.append((clause, token_counts))

            for token in set(tokens):
                self.df[token] = self.df.get(token, 0) + 1

        num_docs = len(self.clauses)

        for token, freq in self.df.items():
            self.idf[token] = math.log(
                (num_docs + 1) / (freq + 0.5)
            ) + 1.0

    def retrieve(self, query, top_n=6):
        query_lower = query.lower()
        query_tokens = self.tokenize(query)

        if not query_tokens:
            return self.clauses[:top_n]

        # Explicit section references in the question
        section_matches = re.findall(
            r"\b\d+\.\d+(?:\.\d+)*\b|§\d+(?:\.\d+)*(?:[a-zA-Z])?",
            query
        )

        section_targets = [
            match.replace("§", "").strip()
            for match in section_matches
        ]

        # Important policy concepts and their relevant clauses.
        # These are deterministic routing hints, not generated answers.
        concept_map = {
            "resource limit": ["§2.4.1"],
            "resource limits": ["§2.4.1"],
            "countable resources": ["§2.4.1", "§2.4.2"],
            "resources": ["§2.4.1", "§2.4.2"],
            "earnings disregard": ["§6.4.1"],
            "income threshold": ["§6.6.1"],
            "income thresholds": ["§6.6.1"],
            "reporting period": ["§4.3.2"],
            "report a change": ["§4.3.2"],
            "change of circumstances": ["§4.3.2", "§9.1.4"],
            "sanction": ["§10.5.1", "§10.5.2", "§10.5.3"],
            "sanctions": ["§10.5.1", "§10.5.2", "§10.5.3"],
            "overpayment": ["§9.1.1", "§9.2.1"],
            "review": ["§11.1.1", "§11.2.1"],
            "appeal": ["§12.1.1", "§12.1.2"],
        }

        target_clauses = set()

        for phrase, clause_ids in concept_map.items():
            if phrase in query_lower:
                target_clauses.update(clause_ids)

        scores = []

        for clause, token_counts in self.doc_token_counts:
            score = 0.0

            # -----------------------------------------
            # 1. TF-IDF score
            # -----------------------------------------
            for token in query_tokens:
                if token in token_counts:
                    tf = token_counts[token]
                    tf_score = 1.0 + math.log(tf)
                    idf_score = self.idf.get(token, 0.0)
                    score += tf_score * idf_score

            clause_id_clean = clause["id"].replace("§", "").strip()

            # -----------------------------------------
            # 2. Exact section match
            # -----------------------------------------
            for target in section_targets:
                if (
                    target == clause_id_clean
                    or target in clause_id_clean
                    or clause_id_clean in target
                ):
                    score += 100.0

            # -----------------------------------------
            # 3. Concept → policy clause boost
            # -----------------------------------------
            if clause["id"] in target_clauses:
                score += 80.0

            scores.append((clause, score))

        scores.sort(key=lambda x: x[1], reverse=True)

        return [item[0] for item in scores[:top_n]]