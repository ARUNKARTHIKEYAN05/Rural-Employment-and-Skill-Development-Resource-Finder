"""Manual Inverted Index implementation for keyword-based Information Retrieval.

Maps each normalized keyword (term) to a posting list of documents containing it,
along with term frequencies and field weights for relevance scoring.

Time Complexities (where T = tokens in doc, Q = query tokens, P = posting list size):
    - index_document(doc_id, fields): O(T)
    - search_keyword(word):           O(1) average lookup + O(P) copy
    - search_multiple_keywords(q):    O(Q + total postings merged)
    - remove_document(doc_id):        O(T_doc)
"""

import math
import re


DEFAULT_STOP_WORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
        "has", "have", "in", "is", "it", "of", "on", "or", "that", "the",
        "this", "to", "was", "were", "will", "with", "under", "into", "via",
    }
)


class InvertedIndex:
    """Inverted Index storing term -> {doc_id: weighted_tf} postings."""

    def __init__(self, stop_words=None):
        self.stop_words = stop_words if stop_words is not None else DEFAULT_STOP_WORDS
        # Primary inverted index structure: term -> {doc_id: score_weight}
        self._index = {}
        # Forward map: doc_id -> set of indexed terms (enables O(T_doc) deletion)
        self._doc_terms = {}
        # Track document term counts and total documents for TF-IDF-style scoring
        self._doc_lengths = {}
        self._total_documents = 0

    def tokenize(self, text):
        """Tokenize raw text into normalized alphanumeric keywords without stop words.

        Splits on non-alphanumeric boundaries (keeping meaningful tokens like 'c', 'ai',
        'it', 'ddu', 'gky', 'pmkvy', '4', '10th', '12th') and removes stop words.
        """
        if not text:
            return []
        cleaned = re.sub(r"[^a-zA-Z0-9]+", " ", str(text).lower())
        tokens = []
        for raw_token in cleaned.split():
            if raw_token in self.stop_words:
                continue
            if len(raw_token) == 1 and not raw_token.isdigit():
                continue
            tokens.append(raw_token)
        return tokens

    def index_document(self, doc_id, text_or_fields):
        """Construct/update postings for a single document.

        Args:
            doc_id (str): Unique resource identifier (e.g., "job:1", "training:3").
            text_or_fields (str | dict[str, tuple[str, float] | str]):
                Either a raw string or a dict mapping field name to text or (text, weight).
                Example: {"title": ("Software Developer", 3.0), "description": ("Python", 1.0)}
        """
        if doc_id in self._doc_terms:
            self.remove_document(doc_id)

        weighted_counts = {}
        raw_token_count = 0

        if isinstance(text_or_fields, dict):
            for field_value in text_or_fields.values():
                if isinstance(field_value, (tuple, list)) and len(field_value) == 2:
                    content, weight = field_value
                    weight = float(weight)
                else:
                    content, weight = field_value, 1.0

                tokens = self.tokenize(content)
                raw_token_count += len(tokens)
                for token in tokens:
                    weighted_counts[token] = weighted_counts.get(token, 0.0) + weight
        else:
            tokens = self.tokenize(text_or_fields)
            raw_token_count = len(tokens)
            for token in tokens:
                weighted_counts[token] = weighted_counts.get(token, 0.0) + 1.0

        for term, weighted_tf in weighted_counts.items():
            if term not in self._index:
                self._index[term] = {}
            self._index[term][doc_id] = weighted_tf

        self._doc_terms[doc_id] = set(weighted_counts.keys())
        self._doc_lengths[doc_id] = max(1, raw_token_count)
        self._total_documents += 1

    def build_index(self, documents):
        """Construct the complete inverted index from an iterable of (doc_id, data) pairs."""
        self.clear()
        for doc_id, data in documents:
            self.index_document(doc_id, data)

    def remove_document(self, doc_id):
        """Remove a document and all of its postings from the index."""
        terms = self._doc_terms.pop(doc_id, None)
        if terms is None:
            return False

        for term in terms:
            postings = self._index.get(term)
            if postings and doc_id in postings:
                del postings[doc_id]
                if not postings:
                    del self._index[term]

        self._doc_lengths.pop(doc_id, None)
        self._total_documents = max(0, self._total_documents - 1)
        return True

    def get_postings(self, keyword):
        """Return the raw posting dictionary {doc_id: weighted_tf} for a single keyword."""
        tokens = self.tokenize(keyword)
        if not tokens:
            return {}
        term = tokens[0]
        return dict(self._index.get(term, {}))

    def search_keyword(self, keyword):
        """Retrieve all resource IDs matching a single keyword, ordered by weight."""
        postings = self.get_postings(keyword)
        ranked = sorted(postings.items(), key=lambda item: (-item[1], str(item[0])))
        return [doc_id for doc_id, _ in ranked]

    def _idf(self, term):
        """Compute smoothed Inverse Document Frequency (IDF) for relevance ranking."""
        df = len(self._index.get(term, {}))
        if df == 0 or self._total_documents == 0:
            return 0.0
        return math.log((1 + self._total_documents) / (1 + df)) + 1.0

    def search_multiple_keywords(self, query, mode="OR", return_scores=False):
        """Retrieve resources matching a multi-keyword query.

        Also supports prefix fallback for partial query terms (e.g., "pyth" matches "python")
        with slightly lower weight so exact matches always rank highest.

        Args:
            query (str): Raw search query such as "Python programming".
            mode (str): "OR" (match any term, rank higher when more match) or
                        "AND" (require every query term to match).
            return_scores (bool): If True, return list of dicts with doc_id, score,
                                  and matched_terms. Otherwise return list of doc_ids.
        """
        tokens = self.tokenize(query)
        if not tokens:
            return []

        unique_tokens = list(dict.fromkeys(tokens))
        mode = mode.upper()

        doc_scores = {}
        doc_matched_terms = {}

        for term in unique_tokens:
            exact_postings = self._index.get(term, {})
            idf_weight = self._idf(term) if exact_postings else 1.0

            term_hits = {}
            if exact_postings:
                for doc_id, tf in exact_postings.items():
                    term_hits[doc_id] = tf * idf_weight

            # Partial-word prefix match fallback when typing incomplete words (>= 3 chars)
            if len(term) >= 3:
                for indexed_term, postings in self._index.items():
                    if indexed_term != term and indexed_term.startswith(term):
                        sub_idf = self._idf(indexed_term) * 0.65
                        for doc_id, tf in postings.items():
                            boost = tf * sub_idf
                            if doc_id not in term_hits or boost > term_hits[doc_id]:
                                term_hits[doc_id] = boost

            for doc_id, score in term_hits.items():
                doc_scores[doc_id] = doc_scores.get(doc_id, 0.0) + score
                doc_matched_terms.setdefault(doc_id, set()).add(term)

        results = []
        total_query_terms = len(unique_tokens)

        for doc_id, raw_score in doc_scores.items():
            matched = doc_matched_terms[doc_id]
            if mode == "AND" and len(matched) < total_query_terms:
                continue

            # Coverage bonus rewards documents matching a higher fraction of query keywords
            coverage = len(matched) / total_query_terms
            length_norm = 1.0 / (1.0 + math.log(self._doc_lengths.get(doc_id, 1)))
            final_score = round(raw_score * (0.65 + 0.35 * coverage) * (0.75 + 0.25 * length_norm), 4)
            results.append(
                {
                    "doc_id": doc_id,
                    "score": final_score,
                    "matched_terms": sorted(matched),
                    "coverage": round(coverage * 100, 1),
                }
            )

        results.sort(key=lambda item: (-item["score"], -len(item["matched_terms"]), str(item["doc_id"])))

        if return_scores:
            return results
        return [item["doc_id"] for item in results]

    def search(self, query, mode="OR", return_scores=False):
        """Primary search interface delegating to search_multiple_keywords."""
        return self.search_multiple_keywords(query, mode=mode, return_scores=return_scores)

    def clear(self):
        """Clear all postings and document metadata."""
        self._index.clear()
        self._doc_terms.clear()
        self._doc_lengths.clear()
        self._total_documents = 0

    def get_stats(self):
        """Return index statistics for inspection and viva demonstration."""
        total_postings = sum(len(postings) for postings in self._index.values())
        return {
            "total_documents": self._total_documents,
            "unique_terms": len(self._index),
            "total_postings": total_postings,
            "sample_terms": sorted(self._index.keys())[:15],
        }
