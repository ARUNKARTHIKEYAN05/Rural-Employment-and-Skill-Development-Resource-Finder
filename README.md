# Rural Employment and Skill Development Resource Finder

A centralized, web-based **Information Retrieval System (IRS)** built as an MCA academic project using **Python, Flask, MySQL, HTML5, CSS3, JavaScript, Bootstrap 5**, and **four manually implemented Advanced Data Structures (ADS)**.

Unlike a basic CRUD portal, **Information Retrieval and ADS integration form the core architecture**:

| Data Structure | File(s) | Real Application Integration | Average Complexity |
| :--- | :--- | :--- | :--- |
| **Trie (Prefix Tree)** | `data_structures/trie_node.py`, `data_structures/trie.py` | Real-time autocomplete suggestions for job titles, skills, courses, and schemes | `O(L)` prefix lookup |
| **Inverted Index** | `data_structures/inverted_index.py` | Weighted multi-keyword search with stop-word removal & TF-IDF-style scoring | `O(1)` term lookup + postings merge |
| **Custom Hash Table** | `data_structures/hash_table.py` | Fast resource identification by ID using polynomial rolling hash & linked-list chaining | `O(1)` average insert/search/delete |
| **Binary Max Heap** | `data_structures/heap.py` | Priority-based job ranking using relevance, base priority, salary, vacancies, recency & deadline | `O(n)` build, `O(log n)` extract |

---

## Key Features

- **Module 1: User Registration & Authentication** — Secure Werkzeug password hashing, Flask session management, CSRF form protection, profile & password updates, role-based access control (User vs Admin).
- **Module 2: Job Finder** — Live Trie autocomplete, keyword search via Inverted Index, location/category/salary filters, Max Heap priority ranking, Hash Table detail lookup.
- **Module 3: Skill Development Finder** — Search by skill/course name, filter by location and training centre, view duration, mode, fees, eligibility, and related jobs.
- **Module 4: Government Schemes** — Verified official Government of India schemes (`MGNREGA`, `PMKVY 4.0`, `DDU-GKY`, `PMEGP`, `DAY-NRLM`, `PM Vishwakarma`, `RSETI`, `e-Shram`, `NCS`) clearly distinguished with badges from sample demonstration records.
- **Module 5: Job Application Management** — One-click application for logged-in users, database-level UNIQUE constraint + backend duplicate prevention, status tracking (`Pending`, `Under Review`, `Approved`, `Rejected`).
- **Module 6: Admin Dashboard** — Separate admin login, KPI cards, live ADS index diagnostics, user search, full CRUD for Jobs, Training Programmes, and Government Schemes (automatically rebuilding all 4 ADS indexes on every mutation), and application status management.

---

## Folder Structure

```text
Rural-Employment-and-Skill-Development-Resource-Finder/
├── app.py                      # Main Flask application & 18 page routes + JSON APIs
├── config.py                   # Environment-based configuration
├── requirements.txt            # Python dependencies
├── .env.example                # Safe environment variable template
├── backend/
│   ├── auth.py                 # Registration, Werkzeug hashing, RBAC decorators
│   ├── resource_manager.py     # Parameterized MySQL CRUD repository
│   ├── search_engine.py        # Central IRS engine coordinating all 4 ADS structures
│   └── admin.py                # Input validation & admin normalization helpers
├── data_structures/
│   ├── trie_node.py            # Manual TrieNode class
│   ├── trie.py                 # Manual Trie (insert, search, prefix, autocomplete, delete)
│   ├── inverted_index.py       # Manual Inverted Index with weighted TF-IDF scoring
│   ├── hash_table.py           # Manual Hash Table (rolling hash + linked-list chaining)
│   └── heap.py                 # Manual Binary Max Heap (insert, extract_max, heapify)
├── database/
│   ├── database.py             # MySQL Connector pool & parameterized query helper
│   ├── schema.sql              # Normalized schema + verified schemes + sample records
│   └── init_db.py              # Idempotent DB initializer & secure user seeder
├── templates/                  # 18 responsive Jinja2 + Bootstrap 5 templates
│   └── admin/                  # Separate administrator portal templates
├── static/
│   ├── css/style.css           # Navy blue, white & emerald green design system
│   ├── js/script.js            # Live Trie autocomplete & keyboard navigation
│   └── images/                 # Portal hero illustration
├── tests/                      # Unit tests (4 ADS) + Flask/MySQL integration tests
└── docs/
    └── MCA_PROJECT_DOCUMENTATION.md  # Full 21-chapter report + line-by-line ADS viva guide
```

---

## Installation & Local Setup (VS Code / Linux / Windows)

### 1. Prerequisites
- Python **3.10+**
- MySQL Server **8.0+** (or MariaDB **10.11+**) and optionally **MySQL Workbench**
- Visual Studio Code & Google Chrome

### 2. Clone & Create Virtual Environment
```bash
git clone https://github.com/ARUNKARTHIKEYAN05/Rural-Employment-and-Skill-Development-Resource-Finder.git
cd Rural-Employment-and-Skill-Development-Resource-Finder

python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env` and enter your MySQL credentials:
```bash
cp .env.example .env
```
Update `SECRET_KEY`, `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, and `DB_NAME=rural_employment_db`.

### 4. Initialize MySQL Database
Make sure MySQL is running, then run:
```bash
python database/init_db.py
```
This creates `rural_employment_db`, creates all 5 normalized tables (`users`, `jobs`, `training_programs`, `government_schemes`, `applications`), loads verified schemes & sample data, and seeds default accounts using hashed passwords.

*(Alternatively, open `database/schema.sql` in **MySQL Workbench** and execute the script, then run `python database/init_db.py` to seed hashed accounts.)*

### 5. Default Accounts (Change Before Production)
Configured via `.env`:
- **Administrator Login** (`/admin/login`): username `admin`, default password from `ADMIN_DEFAULT_PASSWORD` (`Admin@2026`)
- **Sample Job Seeker Login** (`/login`): username `arun_rural`, default password from `DEMO_USER_PASSWORD` (`User@2026`)

### 6. Run the Application
```bash
python app.py
```
Open Google Chrome and visit `http://127.0.0.1:5000`.

### 7. Run Automated Tests
```bash
pytest -v
```

---

## API Endpoints

- `GET /api/autocomplete?q=<prefix>&scope=<all|jobs|training|schemes>` — Returns Trie prefix suggestions as JSON.
- `GET /api/ads-stats` — Returns live metrics across the Trie, Inverted Index, Hash Table, and Max Heap.

---

## Data Transparency Note

- Government schemes marked **Verified Official Government Scheme** link directly to verified `.gov.in`, `.nic.in`, or `nirdpr.org.in` portals (`last_verified_date` stored in MySQL).
- Jobs, training centres, and the scheme `DEMO-SRDA` marked **Sample Demonstration Record** are illustrative records created for MCA academic demonstration and live testing.

---

## Full Documentation

See [`docs/MCA_PROJECT_DOCUMENTATION.md`](docs/MCA_PROJECT_DOCUMENTATION.md) for all 21 MCA project report chapters (Abstract, Architecture, DFD, Use Case, ER Diagram, Database Design, Testing, Conclusions) plus a **line-by-line ADS explanation for viva preparation**.
