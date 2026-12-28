"""Central Information Retrieval Engine coordinating all four manual ADS structures.

Integration Matrix:
    1. Trie           -> Real-time prefix autocomplete for job titles, skills,
                         training programmes, and government schemes.
    2. Inverted Index -> Multi-keyword weighted search and posting-list retrieval.
    3. Hash Table     -> Fast O(1) average lookup of resource records by ID.
    4. Max Heap       -> Priority-based ranking of job opportunities using relevance,
                         base priority, recency, salary, vacancies, and deadline.
"""

import time
from datetime import date, datetime
from threading import RLock

from data_structures.hash_table import HashTable
from data_structures.heap import MaxHeap
from data_structures.inverted_index import InvertedIndex
from data_structures.trie import Trie


class RuralSearchEngine:
    """Coordinated Information Retrieval Engine built strictly on custom ADS modules."""

    def __init__(self, resource_manager=None):
        self.resource_manager = resource_manager
        self._lock = RLock()

        # 1. Tries for autocomplete suggestions
        self.job_trie = Trie()
        self.training_trie = Trie()
        self.scheme_trie = Trie()
        self.global_trie = Trie()

        # 2. Inverted Index for keyword-based retrieval across all resources
        self.inverted_index = InvertedIndex()

        # 3. Custom Hash Tables for fast O(1) lookup by resource ID
        self.job_table = HashTable(initial_capacity=31)
        self.training_table = HashTable(initial_capacity=31)
        self.scheme_table = HashTable(initial_capacity=31)

        # 4. Binary Max Heap for priority-based job ranking
        self.job_heap = MaxHeap()

        self.last_rebuilt_at = None

    # ------------------------------------------------------- PRIORITY SCORING
    def compute_job_priority(self, job, relevance_score=0.0):
        """Calculate composite priority score for Max Heap ranking.

        Factors:
            - Inverted Index relevance score (when a search query is active)
            - Curated/base job priority_score (0-100)
            - Recency bonus (newly posted jobs get higher score)
            - Vacancy bonus (more openings help more rural candidates)
            - Salary competitiveness bonus
            - Active deadline bonus (expired jobs get penalized)
        """
        base = float(job.get("priority_score") or 50.0)
        vacancies = min(int(job.get("vacancies") or 1), 15)
        vacancy_bonus = vacancies * 0.8

        salary_max = float(job.get("salary_max") or 0.0)
        salary_bonus = min(salary_max / 5000.0, 10.0)

        recency_bonus = 0.0
        created_at = job.get("created_at")
        if isinstance(created_at, datetime):
            days_old = max(0, (datetime.now() - created_at).days)
            recency_bonus = max(0.0, 10.0 - days_old * 0.25)

        deadline_bonus = 0.0
        deadline = job.get("deadline")
        if isinstance(deadline, datetime):
            deadline = deadline.date()
        if isinstance(deadline, date):
            days_left = (deadline - date.today()).days
            if days_left < 0:
                deadline_bonus = -35.0
            elif days_left <= 14:
                deadline_bonus = 8.0  # Closing soon — surface higher
            elif days_left <= 45:
                deadline_bonus = 4.0

        # When relevance_score > 0, weight keyword relevance strongly while preserving priority tie-breaks
        relevance_component = float(relevance_score) * 14.0
        return round(relevance_component + base * 0.55 + vacancy_bonus + salary_bonus + recency_bonus + deadline_bonus, 2)

    # ------------------------------------------------------- INDEX BUILDING
    def rebuild_indexes(self, jobs=None, trainings=None, schemes=None):
        """Rebuild Trie, Inverted Index, Hash Table, and Max Heap from current DB state."""
        with self._lock:
            if self.resource_manager is not None:
                if jobs is None:
                    jobs = self.resource_manager.get_all_jobs(active_only=True)
                if trainings is None:
                    trainings = self.resource_manager.get_all_trainings(active_only=True)
                if schemes is None:
                    schemes = self.resource_manager.get_all_schemes(active_only=True)
            else:
                jobs = jobs or []
                trainings = trainings or []
                schemes = schemes or []

            # Reset all four data structures
            self.job_trie.clear()
            self.training_trie.clear()
            self.scheme_trie.clear()
            self.global_trie.clear()
            self.inverted_index.clear()
            self.job_table.clear()
            self.training_table.clear()
            self.scheme_table.clear()
            self.job_heap.clear()

            # Index Jobs
            heap_entries = []
            for job in jobs:
                jid = int(job["job_id"])
                doc_id = f"job:{jid}"
                job_copy = dict(job)
                computed_priority = self.compute_job_priority(job_copy)
                job_copy["computed_priority"] = computed_priority

                # Hash Table insert for O(1) lookup
                self.job_table.insert(jid, job_copy)

                # Trie inserts (job title + category + key skills)
                meta = {"type": "job", "id": jid, "title": job_copy["title"], "subtitle": job_copy["company"]}
                self.job_trie.insert(job_copy["title"], metadata=meta, weight=3)
                self.global_trie.insert(job_copy["title"], metadata=meta, weight=3)
                if job_copy.get("category"):
                    self.job_trie.insert(job_copy["category"], metadata=meta, weight=1)
                for skill in str(job_copy.get("skills_required", "")).split(","):
                    clean_skill = skill.strip()
                    if clean_skill:
                        self.job_trie.insert(clean_skill, metadata=meta, weight=1)
                        self.global_trie.insert(clean_skill, metadata=meta, weight=1)

                # Inverted Index insert with weighted fields
                self.inverted_index.index_document(
                    doc_id,
                    {
                        "title": (job_copy.get("title", ""), 4.0),
                        "skills": (job_copy.get("skills_required", ""), 3.0),
                        "category": (job_copy.get("category", ""), 2.5),
                        "company": (job_copy.get("company", ""), 2.0),
                        "location": (job_copy.get("location", ""), 2.0),
                        "description": (job_copy.get("description", ""), 1.2),
                        "eligibility": (job_copy.get("eligibility", ""), 1.0),
                    },
                )

                heap_entries.append((computed_priority, jid, job_copy))

            # Build Job Max Heap in O(n) using Floyd's heapify
            self.job_heap.heapify(heap_entries)

            # Index Training Programs
            for training in trainings:
                pid = int(training["program_id"])
                doc_id = f"training:{pid}"
                t_copy = dict(training)

                self.training_table.insert(pid, t_copy)

                meta = {
                    "type": "training",
                    "id": pid,
                    "title": t_copy["title"],
                    "subtitle": t_copy["training_centre"],
                }
                self.training_trie.insert(t_copy["title"], metadata=meta, weight=3)
                self.global_trie.insert(t_copy["title"], metadata=meta, weight=3)
                if t_copy.get("skill_name"):
                    self.training_trie.insert(t_copy["skill_name"], metadata=meta, weight=2)
                    self.global_trie.insert(t_copy["skill_name"], metadata=meta, weight=2)

                self.inverted_index.index_document(
                    doc_id,
                    {
                        "title": (t_copy.get("title", ""), 4.0),
                        "skill_name": (t_copy.get("skill_name", ""), 3.5),
                        "training_centre": (t_copy.get("training_centre", ""), 2.0),
                        "location": (t_copy.get("location", ""), 2.0),
                        "description": (t_copy.get("description", ""), 1.2),
                        "eligibility": (t_copy.get("eligibility", ""), 1.0),
                        "certification": (t_copy.get("certification", ""), 1.0),
                    },
                )

            # Index Government Schemes
            for scheme in schemes:
                sid = int(scheme["scheme_id"])
                doc_id = f"scheme:{sid}"
                s_copy = dict(scheme)

                self.scheme_table.insert(sid, s_copy)

                meta = {
                    "type": "scheme",
                    "id": sid,
                    "title": s_copy["name"],
                    "subtitle": s_copy["short_code"],
                }
                self.scheme_trie.insert(s_copy["name"], metadata=meta, weight=3)
                self.global_trie.insert(s_copy["name"], metadata=meta, weight=3)
                if s_copy.get("short_code"):
                    self.scheme_trie.insert(s_copy["short_code"], metadata=meta, weight=3)
                    self.global_trie.insert(s_copy["short_code"], metadata=meta, weight=3)

                self.inverted_index.index_document(
                    doc_id,
                    {
                        "name": (s_copy.get("name", ""), 4.0),
                        "short_code": (s_copy.get("short_code", ""), 4.0),
                        "category": (s_copy.get("category", ""), 2.5),
                        "ministry": (s_copy.get("ministry", ""), 1.5),
                        "description": (s_copy.get("description", ""), 1.4),
                        "eligibility": (s_copy.get("eligibility", ""), 1.2),
                        "benefits": (s_copy.get("benefits", ""), 1.2),
                    },
                )

            self.last_rebuilt_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            return self.get_system_stats()

    # ---------------------------------------------------- 1. TRIE AUTOCOMPLETE
    def autocomplete(self, prefix, scope="all", limit=8):
        """Return Trie-powered autocomplete suggestions for jobs, training, schemes, or all."""
        with self._lock:
            scope = (scope or "all").lower()
            if scope == "jobs":
                trie = self.job_trie
            elif scope == "training":
                trie = self.training_trie
            elif scope == "schemes":
                trie = self.scheme_trie
            else:
                trie = self.global_trie
            return trie.autocomplete(prefix, limit=limit)

    # --------------------------------------------- 3. HASH TABLE FAST LOOKUP
    def get_job_fast(self, job_id):
        """Retrieve a job record in average O(1) time via the custom Hash Table."""
        with self._lock:
            return self.job_table.search(int(job_id))

    def get_training_fast(self, program_id):
        """Retrieve a training programme in average O(1) time via the custom Hash Table."""
        with self._lock:
            return self.training_table.search(int(program_id))

    def get_scheme_fast(self, scheme_id):
        """Retrieve a government scheme in average O(1) time via the custom Hash Table."""
        with self._lock:
            return self.scheme_table.search(int(scheme_id))

    # --------------------------------------------- 4. MAX HEAP JOB RANKING
    def get_top_ranked_jobs(self, limit=6):
        """Extract top-K highest-priority job opportunities from the global Max Heap."""
        with self._lock:
            entries = self.job_heap.get_top_k(k=limit)
            ranked = []
            for entry in entries:
                job = dict(entry.payload)
                job["heap_priority"] = round(entry.priority, 2)
                ranked.append(job)
            return ranked

    # ----------------------------------------------- SEARCH JOBS (ALL 4 ADS)
    def search_jobs(self, query="", location="", category="", min_salary=None, max_salary=None):
        """Search and filter jobs using Inverted Index + Hash Table + Max Heap."""
        start_time = time.perf_counter()
        with self._lock:
            query_clean = (query or "").strip()
            hash_lookups = 0
            matched_map = {}

            if query_clean:
                # Step 1: Retrieve matching document IDs via Inverted Index
                hits = self.inverted_index.search_multiple_keywords(query_clean, mode="OR", return_scores=True)
                for hit in hits:
                    if hit["doc_id"].startswith("job:"):
                        jid = int(hit["doc_id"].split(":", 1)[1])
                        matched_map[jid] = hit
                candidate_ids = list(matched_map.keys())
            else:
                # No keyword -> consider all jobs from the Max Heap / Hash Table
                candidate_ids = self.job_table.keys()

            # Step 2: Resolve full records via custom Hash Table & apply filters
            filtered_heap = MaxHeap()
            loc_lower = (location or "").strip().lower()
            cat_lower = (category or "").strip().lower()

            for jid in candidate_ids:
                job = self.job_table.search(jid)
                hash_lookups += 1
                if not job:
                    continue

                if loc_lower and loc_lower not in str(job.get("location", "")).lower():
                    continue
                if cat_lower and cat_lower != str(job.get("category", "")).lower():
                    continue
                if min_salary is not None and float(job.get("salary_max") or 0) < float(min_salary):
                    continue
                if max_salary is not None and float(job.get("salary_min") or 0) > float(max_salary):
                    continue

                hit = matched_map.get(jid)
                relevance = hit["score"] if hit else 0.0
                priority = self.compute_job_priority(job, relevance_score=relevance)

                enriched = dict(job)
                enriched["relevance_score"] = round(relevance, 2)
                enriched["heap_priority"] = priority
                enriched["matched_terms"] = hit["matched_terms"] if hit else []
                enriched["coverage"] = hit["coverage"] if hit else 100.0
                # Step 3: Insert into Max Heap for priority ranking
                filtered_heap.insert(priority, jid, enriched)

            # Step 4: Extract ordered results from Max Heap (highest priority first)
            results = []
            while not filtered_heap.is_empty():
                results.append(filtered_heap.extract_max().payload)

            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 3)
            trace = {
                "query": query_clean,
                "elapsed_ms": elapsed_ms,
                "tokens": self.inverted_index.tokenize(query_clean) if query_clean else [],
                "inverted_index_hits": len(candidate_ids) if query_clean else self.job_table.size(),
                "hash_table_lookups": hash_lookups,
                "max_heap_returned": len(results),
                "top_priority": results[0]["heap_priority"] if results else 0.0,
                "trie_suggestions": self.job_trie.autocomplete_words(query_clean, limit=5) if query_clean else [],
            }
            return results, trace

    # ------------------------------------------------- SEARCH TRAINING
    def search_trainings(self, query="", location="", centre=""):
        """Search and filter training programmes via Inverted Index + Hash Table."""
        start_time = time.perf_counter()
        with self._lock:
            query_clean = (query or "").strip()
            matched_map = {}
            hash_lookups = 0

            if query_clean:
                hits = self.inverted_index.search_multiple_keywords(query_clean, mode="OR", return_scores=True)
                for hit in hits:
                    if hit["doc_id"].startswith("training:"):
                        pid = int(hit["doc_id"].split(":", 1)[1])
                        matched_map[pid] = hit
                candidate_ids = list(matched_map.keys())
            else:
                candidate_ids = self.training_table.keys()

            results = []
            loc_lower = (location or "").strip().lower()
            centre_lower = (centre or "").strip().lower()

            for pid in candidate_ids:
                item = self.training_table.search(pid)
                hash_lookups += 1
                if not item:
                    continue
                if loc_lower and loc_lower not in str(item.get("location", "")).lower():
                    continue
                if centre_lower and centre_lower != str(item.get("training_centre", "")).lower():
                    continue

                hit = matched_map.get(pid)
                enriched = dict(item)
                enriched["relevance_score"] = round(hit["score"], 2) if hit else 0.0
                enriched["matched_terms"] = hit["matched_terms"] if hit else []
                results.append(enriched)

            if query_clean:
                results.sort(key=lambda r: (-r["relevance_score"], r["title"].lower()))
            else:
                results.sort(key=lambda r: r["title"].lower())

            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 3)
            trace = {
                "query": query_clean,
                "elapsed_ms": elapsed_ms,
                "tokens": self.inverted_index.tokenize(query_clean) if query_clean else [],
                "inverted_index_hits": len(candidate_ids),
                "hash_table_lookups": hash_lookups,
                "returned": len(results),
            }
            return results, trace

    # ------------------------------------------------- SEARCH SCHEMES
    def search_schemes(self, query="", category="", verified_filter="all"):
        """Search government schemes using Inverted Index + Hash Table."""
        start_time = time.perf_counter()
        with self._lock:
            query_clean = (query or "").strip()
            matched_map = {}
            hash_lookups = 0

            if query_clean:
                hits = self.inverted_index.search_multiple_keywords(query_clean, mode="OR", return_scores=True)
                for hit in hits:
                    if hit["doc_id"].startswith("scheme:"):
                        sid = int(hit["doc_id"].split(":", 1)[1])
                        matched_map[sid] = hit
                candidate_ids = list(matched_map.keys())
            else:
                candidate_ids = self.scheme_table.keys()

            results = []
            cat_lower = (category or "").strip().lower()
            for sid in candidate_ids:
                item = self.scheme_table.search(sid)
                hash_lookups += 1
                if not item:
                    continue
                if cat_lower and cat_lower != str(item.get("category", "")).lower():
                    continue
                if verified_filter == "verified" and not item.get("is_verified"):
                    continue
                if verified_filter == "sample" and item.get("is_verified"):
                    continue

                hit = matched_map.get(sid)
                enriched = dict(item)
                enriched["relevance_score"] = round(hit["score"], 2) if hit else 0.0
                enriched["matched_terms"] = hit["matched_terms"] if hit else []
                results.append(enriched)

            if query_clean:
                results.sort(key=lambda r: (-r["relevance_score"], -int(r.get("is_verified", 0)), r["name"].lower()))
            else:
                results.sort(key=lambda r: (-int(r.get("is_verified", 0)), r["name"].lower()))

            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 3)
            trace = {
                "query": query_clean,
                "elapsed_ms": elapsed_ms,
                "tokens": self.inverted_index.tokenize(query_clean) if query_clean else [],
                "inverted_index_hits": len(candidate_ids),
                "hash_table_lookups": hash_lookups,
                "returned": len(results),
            }
            return results, trace

    # ------------------------------------------------- UNIFIED GLOBAL SEARCH
    def global_search(self, query, resource_type="all"):
        """Coordinate all four ADS structures to retrieve jobs, training, and schemes."""
        start_time = time.perf_counter()
        query_clean = (query or "").strip()
        resource_type = (resource_type or "all").lower()

        with self._lock:
            trie_suggestions = self.global_trie.autocomplete(query_clean, limit=6) if query_clean else []
            tokens = self.inverted_index.tokenize(query_clean) if query_clean else []

            jobs, trainings, schemes = [], [], []
            hash_lookups = 0
            posting_hits = 0

            if query_clean:
                hits = self.inverted_index.search_multiple_keywords(query_clean, mode="OR", return_scores=True)
                posting_hits = len(hits)
                job_heap = MaxHeap()

                for hit in hits:
                    prefix, raw_id = hit["doc_id"].split(":", 1)
                    rid = int(raw_id)

                    if prefix == "job" and resource_type in ("all", "jobs"):
                        record = self.job_table.search(rid)
                        hash_lookups += 1
                        if record:
                            enriched = dict(record)
                            enriched["relevance_score"] = round(hit["score"], 2)
                            enriched["matched_terms"] = hit["matched_terms"]
                            priority = self.compute_job_priority(record, relevance_score=hit["score"])
                            enriched["heap_priority"] = priority
                            job_heap.insert(priority, rid, enriched)

                    elif prefix == "training" and resource_type in ("all", "training"):
                        record = self.training_table.search(rid)
                        hash_lookups += 1
                        if record:
                            enriched = dict(record)
                            enriched["relevance_score"] = round(hit["score"], 2)
                            enriched["matched_terms"] = hit["matched_terms"]
                            trainings.append(enriched)

                    elif prefix == "scheme" and resource_type in ("all", "schemes"):
                        record = self.scheme_table.search(rid)
                        hash_lookups += 1
                        if record:
                            enriched = dict(record)
                            enriched["relevance_score"] = round(hit["score"], 2)
                            enriched["matched_terms"] = hit["matched_terms"]
                            schemes.append(enriched)

                while not job_heap.is_empty():
                    jobs.append(job_heap.extract_max().payload)
                trainings.sort(key=lambda x: (-x["relevance_score"], x["title"].lower()))
                schemes.sort(key=lambda x: (-x["relevance_score"], -int(x.get("is_verified", 0)), x["name"].lower()))
            else:
                if resource_type in ("all", "jobs"):
                    jobs = self.get_top_ranked_jobs(limit=12)
                    hash_lookups += len(jobs)
                if resource_type in ("all", "training"):
                    trainings = sorted(self.training_table.values(), key=lambda x: x["title"].lower())
                    hash_lookups += len(trainings)
                if resource_type in ("all", "schemes"):
                    schemes = sorted(
                        self.scheme_table.values(),
                        key=lambda x: (-int(x.get("is_verified", 0)), x["name"].lower()),
                    )
                    hash_lookups += len(schemes)

            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 3)
            trace = {
                "query": query_clean,
                "elapsed_ms": elapsed_ms,
                "tokens": tokens,
                "trie_suggestions": [s["text"] for s in trie_suggestions],
                "trie_nodes_total": self.global_trie.get_stats()["total_nodes"],
                "inverted_index_hits": posting_hits,
                "unique_indexed_terms": self.inverted_index.get_stats()["unique_terms"],
                "hash_table_lookups": hash_lookups,
                "hash_table_load_factor": self.job_table.load_factor(),
                "max_heap_top_score": jobs[0].get("heap_priority", 0.0) if jobs else 0.0,
                "total_results": len(jobs) + len(trainings) + len(schemes),
            }
            return {
                "jobs": jobs,
                "trainings": trainings,
                "schemes": schemes,
                "suggestions": trie_suggestions,
                "trace": trace,
            }

    def get_system_stats(self):
        """Return live metrics across all four ADS structures for dashboards and viva demos."""
        with self._lock:
            return {
                "last_rebuilt_at": self.last_rebuilt_at,
                "trie": {
                    "global": self.global_trie.get_stats(),
                    "jobs": self.job_trie.get_stats(),
                    "training": self.training_trie.get_stats(),
                    "schemes": self.scheme_trie.get_stats(),
                },
                "inverted_index": self.inverted_index.get_stats(),
                "hash_table": {
                    "jobs": self.job_table.get_stats(),
                    "training": self.training_table.get_stats(),
                    "schemes": self.scheme_table.get_stats(),
                },
                "max_heap": {
                    "jobs": self.job_heap.get_stats(),
                    "top_preview": [
                        {
                            "job_id": e.item_id,
                            "title": e.payload["title"],
                            "priority": round(e.priority, 2),
                        }
                        for e in self.job_heap.get_top_k(5)
                    ],
                },
            }
