# MCA Project Documentation
## Rural Employment and Skill Development Resource Finder

**Domain:** Information Retrieval System (IRS)  
**Technology Stack:** Python 3, Flask, MySQL, HTML5, CSS3, JavaScript, Bootstrap 5, Bootstrap Icons  
**Core Focus:** Manual Implementation and Live Integration of Advanced Data Structures (Trie, Inverted Index, Custom Hash Table, Binary Max Heap)

---

## 1. Abstract

Rural job seekers, youth, artisans, and self-help group members frequently struggle to discover local employment opportunities, vocational training centres, and verified government welfare schemes because information is scattered across disconnected websites and paper notices. **Rural Employment and Skill Development Resource Finder** is a centralized web-based **Information Retrieval System (IRS)** designed to solve this challenge using manually implemented **Advanced Data Structures (ADS)** integrated directly into a full-stack Python Flask and MySQL application.

Instead of relying purely on slow SQL `LIKE '%keyword%'` queries, the system coordinates four custom Python data structures: a **Trie** for prefix autocomplete, an **Inverted Index** for weighted multi-keyword search, a **Custom Hash Table** (polynomial rolling hash with linked-list separate chaining) for fast `O(1)` average lookup by resource ID, and a **Binary Max Heap** for priority-based ranking of job opportunities. All indexes rebuild automatically whenever administrators add, edit, or delete resources.

---

## 2. Introduction

India's rural workforce represents a massive pool of talent across agriculture, renewable energy, manufacturing, healthcare, traditional crafts, and emerging digital services. Government initiatives such as **MGNREGA**, **PMKVY 4.0**, **DDU-GKY**, **PMEGP**, **DAY-NRLM**, **PM Vishwakarma**, **RSETI**, **e-Shram**, and **NCS** provide substantial support, yet awareness and discoverability remain key barriers. This platform unifies job discovery, skill training lookup, verified scheme referencing, and application tracking into one accessible, responsive web portal.

---

## 3. Problem Identification

1. **Fragmented Resources:** Jobs, training courses, and government schemes live across separate portals with inconsistent navigation.
2. **Inefficient Search:** Simple substring matching fails on multi-word queries, provides no relevance ranking, and lacks real-time typing suggestions.
3. **Lack of Transparency:** Rural users need clear differentiation between **verified official government schemes** and **sample/unverified listings**.
4. **Manual Application Tracking:** Applicants often submit duplicate requests or have no visibility into review statuses (`Pending`, `Under Review`, `Approved`, `Rejected`).

---

## 4. Existing System

- Static notice boards and scattered departmental PDFs/portals.
- Basic CRUD websites using only SQL `LIKE` scans (`O(N * M)` per query) with no ranking, no prefix autocomplete, and no in-memory indexing.
- Absence of live administrative dashboards showing index health and application workflows.

---

## 5. Proposed System

A modular, responsive **Information Retrieval System** featuring:
- A dedicated **Search Engine Coordinator** (`backend/search_engine.py`) orchestrating **Trie + Inverted Index + Hash Table + Max Heap**.
- Secure role-based authentication (`Werkzeug` salted password hashing, HTTP-only Flask sessions, CSRF tokens, parameterized SQL queries).
- Explicit verification badges separating verified official `.gov.in`/`.nic.in` schemes from sample demonstration data.
- Live **ADS Execution Trace** visible on Search Results and Job Finder pages for academic evaluation.

---

## 6. Project Objectives

1. Build a unified platform connecting rural users with jobs, skill training, and government schemes.
2. Implement **Trie**, **Inverted Index**, **Hash Table**, and **Max Heap** manually in Python without library shortcuts.
3. Integrate all four data structures into real search, autocomplete, lookup, and ranking workflows.
4. Provide secure user registration, duplicate-proof job application submission, and status tracking.
5. Provide an administrator portal to manage records and automatically keep ADS search indexes synchronized.
6. Verify correctness using automated unit tests and Flask/MySQL integration tests.

---

## 7. Hardware Requirements

- **Processor:** Dual-core CPU (Intel i3 / Ryzen 3 or higher)
- **RAM:** Minimum 4 GB (8 GB recommended)
- **Storage:** Minimum 2 GB free disk space
- **Network:** Standard broadband/Wi-Fi for Google Fonts, Bootstrap CDN, and official portal links

---

## 8. Software Requirements

- **Operating System:** Windows 10/11, Linux (Ubuntu 22.04/24.04), or macOS
- **Language:** Python 3.10+
- **Web Framework:** Flask 3.x, Werkzeug 3.x, python-dotenv
- **Database:** MySQL Server 8.0+ / MariaDB 10.11+ & MySQL Workbench
- **Frontend:** HTML5, CSS3, JavaScript (ES6+), Bootstrap 5.3, Bootstrap Icons 1.11
- **Testing:** pytest
- **IDE / Browser:** Visual Studio Code, Google Chrome

---

## 9. System Architecture

```mermaid
flowchart TD
    U[Rural Job Seeker / Admin Browser] -->|HTTP + AJAX /api/autocomplete| F[Flask Application - app.py]
    F --> A[Auth & RBAC - backend/auth.py]
    F --> R[Resource Manager - backend/resource_manager.py]
    F --> SE[Search Engine Coordinator - backend/search_engine.py]
    R -->|Parameterized SQL| DB[(MySQL: rural_employment_db)]
    SE --> T[Trie - Autocomplete]
    SE --> II[Inverted Index - Keyword IR]
    SE --> HT[Custom Hash Table - Fast Lookup]
    SE --> MH[Binary Max Heap - Job Ranking]
    A --> DB
    R -->|On Create / Update / Delete| SE
```

---

## 10. Data Flow Diagram (DFD)

```mermaid
flowchart LR
    User([Job Seeker]) -->|1. Register / Login| Auth[Auth Module]
    Auth -->|Hashed Credentials| DB[(MySQL DB)]
    User -->|2. Type Prefix / Query| SE[IRS Search Engine]
    SE -->|Prefix Suggestions| User
    SE -->|Ranked Results + Trace| User
    User -->|3. Submit Application| AppMod[Application Manager]
    AppMod -->|Unique Check & Insert| DB
    Admin([Administrator]) -->|4. CRUD Resources| AdmMod[Admin Module]
    AdmMod -->|SQL Write| DB
    AdmMod -->|Trigger rebuild_indexes| SE
    Admin -->|5. Update App Status| AppMod
```

---

## 11. Use Case Diagram

```mermaid
flowchart LR
    subgraph Portal[Rural Employment & Skill Development Resource Finder]
        UC1((Register & Login))
        UC2((Search Jobs with Autocomplete))
        UC3((Filter Skill Training))
        UC4((Browse Verified Schemes))
        UC5((Apply for Job))
        UC6((Track Application Status))
        UC7((Manage Jobs / Training / Schemes))
        UC8((Review & Update Applications))
        UC9((Rebuild ADS Indexes))
    end
    Guest[Visitor] --> UC1
    Guest --> UC2
    Guest --> UC3
    Guest --> UC4
    User[Registered User] --> UC2
    User --> UC3
    User --> UC4
    User --> UC5
    User --> UC6
    Admin[Administrator] --> UC7
    Admin --> UC8
    Admin --> UC9
```

---

## 12. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    USERS ||--o{ APPLICATIONS : submits
    JOBS ||--o{ APPLICATIONS : receives
    USERS ||--o{ JOBS : posts
    USERS ||--o{ TRAINING_PROGRAMS : creates

    USERS {
        int user_id PK
        varchar full_name
        varchar email UK
        varchar phone
        varchar username UK
        varchar password_hash
        enum role
        varchar location
        varchar qualification
        text skills
        timestamp created_at
    }
    JOBS {
        int job_id PK
        varchar title
        varchar company
        varchar category
        varchar location
        decimal salary_min
        decimal salary_max
        enum employment_type
        date deadline
        decimal priority_score
        tinyint is_verified
        int posted_by FK
    }
    TRAINING_PROGRAMS {
        int program_id PK
        varchar title
        varchar skill_name
        varchar training_centre
        varchar location
        varchar duration
        enum mode
        varchar fees
        tinyint is_verified
        int created_by FK
    }
    GOVERNMENT_SCHEMES {
        int scheme_id PK
        varchar name
        varchar short_code UK
        varchar ministry
        varchar category
        text eligibility
        text benefits
        varchar official_url
        tinyint is_verified
    }
    APPLICATIONS {
        int application_id PK
        int user_id FK
        int job_id FK
        varchar qualification_summary
        text cover_note
        enum status
        text admin_remarks
        timestamp applied_at
    }
```

---

## 13. Module Description

| Module | Responsible Files | Core Responsibilities |
| :--- | :--- | :--- |
| **User Registration & Login** | `backend/auth.py`, `templates/register.html`, `templates/login.html`, `templates/profile.html` | Input validation, Werkzeug salted hashing, session lifecycle, RBAC decorators (`login_required`, `user_required`, `admin_required`), profile & password management |
| **Job Finder** | `app.py`, `backend/search_engine.py`, `templates/jobs.html`, `templates/job_details.html` | Keyword search, Trie autocomplete, location/category/salary filters, Max Heap priority display, Hash Table detail lookup |
| **Skill Development** | `app.py`, `backend/search_engine.py`, `templates/training.html`, `templates/training_details.html` | Course search by skill name, location & centre filtering, duration/mode/eligibility details, related job matching |
| **Government Schemes** | `database/schema.sql`, `templates/schemes.html` | Searchable verified official scheme directory with `.gov.in`/`.nic.in` links and distinct `Sample Demonstration Record` tags |
| **Job Application Management** | `backend/resource_manager.py`, `templates/applications.html`, `templates/admin/manage_applications.html` | Submission, DB unique-constraint duplicate block, status tracking (`Pending`, `Under Review`, `Approved`, `Rejected`), admin remarks |
| **Admin Dashboard** | `backend/admin.py`, `templates/admin/*.html` | Separate admin auth, KPI metrics, registered user search, CRUD for all 3 resource types, live ADS index rebuild button |

---

## 14. Data Structures and Algorithms (With Complexity & Viva Guide)

### A. Trie (Prefix Tree) — `data_structures/trie_node.py` & `data_structures/trie.py`
- **Purpose:** Instant prefix-based autocomplete suggestions for job titles, skills, training courses, and government schemes.
- **Complexity:** `insert` `O(L)`, `search` `O(L)`, `starts_with` `O(L)`, `delete` `O(L)`, `autocomplete` `O(L + subtree nodes)`. Space: `O(total characters)`.
- **Line-by-Line Viva Explanation:**
  1. `TrieNode.__init__`: Creates an empty `children` dictionary (mapping each lowercase character to the next node), sets `is_end_of_word = False`, stores original display `word`, tracks `frequency` for ranking, and holds `metadata` links.
  2. `Trie.insert(word, metadata, weight)`: Normalizes spaces and case, loops character-by-character from `self.root`, creates missing child nodes on demand, marks the last node `is_end_of_word = True`, increments `frequency`, and attaches metadata.
  3. `_traverse_to_node(prefix)`: Walks downward along characters of the prefix; returns `None` immediately if any character is absent.
  4. `search(word)` vs `starts_with(prefix)`: `search` requires `node.is_end_of_word == True`; `starts_with` only checks that `node is not None`.
  5. `_collect_words(node, results)`: Recursive Depth-First Search (DFS) gathering every completed phrase inside the prefix subtree.
  6. `autocomplete(prefix, limit)`: Traverses to prefix node, collects descendants, sorts by `(-frequency, len(text), text.lower())`, and returns the top `limit` suggestions.
  7. `delete(word)`: Recursively walks down, unmarks `is_end_of_word`, and prunes unused leaf nodes bottom-up so memory stays clean.

### B. Inverted Index — `data_structures/inverted_index.py`
- **Purpose:** Fast multi-keyword search with field weighting and TF-IDF-style relevance ranking.
- **Complexity:** `index_document` `O(T)`, `search_keyword` `O(1)` lookup + `O(P)` sort, `remove_document` `O(T_doc)`.
- **Line-by-Line Viva Explanation:**
  1. `DEFAULT_STOP_WORDS`: Filters common filler words (`the`, `for`, `and`, `in`) that dilute search accuracy.
  2. `tokenize(text)`: Lowercases text, strips punctuation using regex `[^a-zA-Z0-9]+`, splits on spaces, and skips stop words.
  3. `index_document(doc_id, text_or_fields)`: First deletes any previous entry for `doc_id`, then multiplies each keyword's frequency by its field weight (e.g., `title = 4.0`, `skills = 3.0`, `description = 1.2`) and updates `_index[term][doc_id]`.
  4. `_idf(term)`: Computes smoothed Inverse Document Frequency `log((1 + N) / (1 + df)) + 1` so rare, specific keywords (`biogas`, `mgnrega`) score higher than generic words (`rural`).
  5. `search_multiple_keywords(query, mode)`: Computes exact term matches plus prefix fallback for partial tokens (≥ 3 chars), enforces `AND` or `OR` logic, adds a query coverage bonus and length normalization, and returns ranked resource IDs with matched terms.

### C. Custom Hash Table — `data_structures/hash_table.py`
- **Purpose:** Fast average `O(1)` resource lookup by ID without using Python's built-in `dict`.
- **Complexity:** Average `O(1)` insert/search/delete; worst-case `O(n)` if all keys collide into one bucket chain.
- **Line-by-Line Viva Explanation:**
  1. `HashNode`: Manual singly linked list node holding `key`, `value`, and `next` pointer.
  2. `HashTable.__init__`: Allocates a bucket list of `None` values of prime length (`31`) to spread hashes evenly.
  3. `hash_function(key)`: Computes polynomial rolling hash `h = (h * 31 + ord(ch)) % capacity`.
  4. `_insert_without_rehash(key, value)`: Walks the bucket's linked list to update existing keys; otherwise increments `_collision_count` if occupied and prepends a new `HashNode` at the head in `O(1)`.
  5. `_rehash()`: Triggered automatically when load factor exceeds `0.75`. Doubles capacity to the next prime number and reinserts every node across the larger array.
  6. `search(key)` & `delete(key)`: Computes bucket index, walks only that short linked-list chain to return the value or unlink the node cleanly.

### D. Binary Max Heap — `data_structures/heap.py`
- **Purpose:** Priority-based ranking of job opportunities (without using `heapq`).
- **Complexity:** `insert` `O(log n)`, `extract_max` `O(log n)`, `peek` `O(1)`, `heapify` (Floyd's build) `O(n)`.
- **Line-by-Line Viva Explanation:**
  1. `HeapEntry`: Stores numeric `priority`, `item_id`, `payload`, and deterministic `tie_breaker`.
  2. Tree index math over Python list: `_parent(i) = (i-1)//2`, `_left(i) = 2*i+1`, `_right(i) = 2*i+2`.
  3. `heapify_up(index)`: Swaps newly appended node with its parent while higher priority (restores Max Heap upward).
  4. `heapify_down(index)`: Compares node with left & right children and swaps down with the largest child until heap order holds.
  5. `heapify(entries)`: Bottom-up Floyd's construction starting from `(n // 2) - 1` down to `0` builds the heap in linear `O(n)` time.
  6. `extract_max()`: Saves root (`_heap[0]`), moves last element to root, pops tail, and runs `heapify_down(0)`.
  7. `get_top_k(k)`: Clones the internal array temporarily so top jobs can be displayed on the home page without destroying the live heap.

---

## 15. Database Design

Database: `rural_employment_db` (`utf8mb4` InnoDB engine)

1. **`users`** — PK `user_id`, UNIQUE `email` & `username`, `password_hash`, `role` (`'user'|'admin'`), timestamps.
2. **`jobs`** — PK `job_id`, FK `posted_by -> users.user_id`, `CHECK (salary_max >= salary_min)`, `priority_score`, `is_verified`, `data_source`, indexes on `category`, `location`, `deadline`.
3. **`training_programs`** — PK `program_id`, FK `created_by -> users.user_id`, indexes on `skill_name`, `location`, `training_centre`.
4. **`government_schemes`** — PK `scheme_id`, UNIQUE `short_code`, `official_url`, `is_verified`, `last_verified_date`, `data_source`.
5. **`applications`** — PK `application_id`, FK `user_id -> users.user_id` (`ON DELETE CASCADE`), FK `job_id -> jobs.job_id` (`ON DELETE CASCADE`), **UNIQUE `(user_id, job_id)`** to guarantee duplicate prevention at database level, `status` ENUM (`Pending`, `Under Review`, `Approved`, `Rejected`).

---

## 16. Implementation Summary

- **Parameterized SQL Everywhere:** Every query uses `%s` placeholders in `database/database.py` to prevent SQL injection.
- **Security Controls:** `werkzeug.security.generate_password_hash` / `check_password_hash`, HTTP-only cookies, `SameSite=Lax`, session rotation on login, CSRF tokens verified via `secrets.compare_digest`.
- **Automatic Index Synchronization:** Creating, editing, or deleting a Job, Training Programme, or Government Scheme triggers `search_engine.rebuild_indexes()` immediately.

---

## 17. Testing

Automated test suite (`pytest -v`) validates all core modules:
- **`tests/test_trie.py`:** Insert, exact search, case-insensitivity, prefix matching, autocomplete ranking, deletion pruning.
- **`tests/test_inverted_index.py`:** Tokenization, stop-word removal, single/multi-keyword `AND`/`OR` queries, prefix fallback, removal.
- **`tests/test_hash_table.py`:** Insert, update, search, delete, forced collision chaining, automatic prime-sized rehashing.
- **`tests/test_heap.py`:** Insert, peek, extract-max descending order, Floyd's `heapify`, non-destructive `get_top_k`.
- **`tests/test_app_integration.py`:** Live MySQL connectivity, all public routes HTTP 200, Trie autocomplete API, ADS stats API, user registration, login, job application, duplicate application block, RBAC admin route guard, and full Admin CRUD + live Trie/Inverted Index rebuild verification.

Result: **16 passed in 1.89s**.

---

## 18. Advantages

1. Sub-millisecond autocomplete and keyword search powered by real in-memory ADS implementations.
2. Clear ranking logic combining keyword relevance with practical job attributes via Max Heap.
3. Transparent separation between verified official government schemes and academic sample records.
4. Strong security posture (hashed passwords, CSRF tokens, RBAC, parameterized SQL, DB-level duplicate protection).
5. Clean, responsive navy-white-green UI usable on both mobile phones and desktops.

---

## 19. Limitations

1. In-memory ADS structures operate inside the single Flask process (multi-worker deployments would require a shared search service or Redis-backed sync).
2. Job and training listings included by default are sample records meant for demonstration (unlike verified official scheme links).
3. Currently supports English keyword tokenization only.

---

## 20. Future Enhancements

1. Multilingual support (Tamil, Hindi, Telugu, etc.) with transliteration and voice-based search for rural accessibility.
2. Real-time email/SMS notifications when application statuses change.
3. Automated syncing with official Government APIs (e.g., NCS/Skill India APIs where publicly authorized).
4. Resume PDF upload and automated skill extraction into the Inverted Index.

---

## 21. Conclusion

The **Rural Employment and Skill Development Resource Finder** successfully demonstrates how classic **Data Structures and Algorithms** — Trie, Inverted Index, Hash Table, and Max Heap — transform a standard database web application into a fast, explainable, and production-structured **Information Retrieval System**. All modules, security controls, database constraints, UI pages, and automated tests work together harmoniously for live academic demonstration and real-world rural utility.
