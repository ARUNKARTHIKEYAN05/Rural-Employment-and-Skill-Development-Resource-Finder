-- =============================================================================
-- Rural Employment and Skill Development Resource Finder
-- Database Schema & Initial Sample / Verified Reference Data
-- Engine: MySQL 8.0+ / MariaDB 10.11+
-- =============================================================================

CREATE DATABASE IF NOT EXISTS rural_employment_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE rural_employment_db;

-- -----------------------------------------------------------------------------
-- 1. USERS TABLE
-- Stores registered rural job seekers and administrators.
-- Passwords are stored exclusively as Werkzeug salted hashes.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    username VARCHAR(60) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('user', 'admin') NOT NULL DEFAULT 'user',
    location VARCHAR(120) DEFAULT '',
    qualification VARCHAR(120) DEFAULT '',
    skills TEXT DEFAULT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_users_email UNIQUE (email),
    CONSTRAINT uq_users_username UNIQUE (username),
    INDEX idx_users_role (role)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 2. JOBS TABLE
-- Stores employment opportunities (clearly marked as sample records unless verified).
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS jobs (
    job_id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(150) NOT NULL,
    company VARCHAR(150) NOT NULL,
    category VARCHAR(80) NOT NULL,
    location VARCHAR(120) NOT NULL,
    salary_min DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    salary_max DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    employment_type ENUM('Full-Time', 'Part-Time', 'Contract', 'Apprenticeship', 'Seasonal') NOT NULL DEFAULT 'Full-Time',
    description TEXT NOT NULL,
    eligibility TEXT NOT NULL,
    skills_required VARCHAR(255) NOT NULL DEFAULT '',
    vacancies INT NOT NULL DEFAULT 1,
    deadline DATE NOT NULL,
    priority_score DECIMAL(5, 2) NOT NULL DEFAULT 50.00,
    is_verified TINYINT(1) NOT NULL DEFAULT 0,
    data_source VARCHAR(100) NOT NULL DEFAULT 'Sample Demonstration Record',
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    posted_by INT DEFAULT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_jobs_posted_by FOREIGN KEY (posted_by) REFERENCES users(user_id) ON DELETE SET NULL,
    CONSTRAINT chk_salary_range CHECK (salary_max >= salary_min),
    INDEX idx_jobs_category (category),
    INDEX idx_jobs_location (location),
    INDEX idx_jobs_deadline (deadline),
    INDEX idx_jobs_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 3. TRAINING PROGRAMS TABLE
-- Stores skill development courses and training centre information.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS training_programs (
    program_id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(160) NOT NULL,
    skill_name VARCHAR(120) NOT NULL,
    training_centre VARCHAR(160) NOT NULL,
    location VARCHAR(120) NOT NULL,
    duration VARCHAR(60) NOT NULL,
    mode ENUM('Offline', 'Online', 'Hybrid') NOT NULL DEFAULT 'Offline',
    fees VARCHAR(60) NOT NULL DEFAULT 'Free',
    description TEXT NOT NULL,
    eligibility TEXT NOT NULL,
    certification VARCHAR(150) DEFAULT '',
    official_link VARCHAR(255) DEFAULT '',
    start_date DATE DEFAULT NULL,
    is_verified TINYINT(1) NOT NULL DEFAULT 0,
    data_source VARCHAR(100) NOT NULL DEFAULT 'Sample Demonstration Record',
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_by INT DEFAULT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_training_created_by FOREIGN KEY (created_by) REFERENCES users(user_id) ON DELETE SET NULL,
    INDEX idx_training_skill (skill_name),
    INDEX idx_training_location (location),
    INDEX idx_training_centre (training_centre),
    INDEX idx_training_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 4. GOVERNMENT SCHEMES TABLE
-- Distinguishes verified official Government of India schemes from sample records.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS government_schemes (
    scheme_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(180) NOT NULL,
    short_code VARCHAR(40) NOT NULL,
    ministry VARCHAR(180) NOT NULL,
    category VARCHAR(80) NOT NULL,
    description TEXT NOT NULL,
    eligibility TEXT NOT NULL,
    benefits TEXT NOT NULL,
    how_to_apply TEXT NOT NULL,
    official_url VARCHAR(500) NOT NULL,
    is_verified TINYINT(1) NOT NULL DEFAULT 1,
    data_source VARCHAR(120) NOT NULL DEFAULT 'Verified Official Government Scheme',
    last_verified_date DATE DEFAULT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_scheme_short_code UNIQUE (short_code),
    INDEX idx_schemes_category (category),
    INDEX idx_schemes_verified (is_verified)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 5. APPLICATIONS TABLE
-- Tracks job applications submitted by registered users.
-- UNIQUE (user_id, job_id) enforces duplicate-application prevention at DB level.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS applications (
    application_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    job_id INT NOT NULL,
    qualification_summary VARCHAR(200) NOT NULL DEFAULT '',
    cover_note TEXT DEFAULT NULL,
    status ENUM('Pending', 'Under Review', 'Approved', 'Rejected') NOT NULL DEFAULT 'Pending',
    admin_remarks TEXT DEFAULT NULL,
    applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_app_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_app_job FOREIGN KEY (job_id) REFERENCES jobs(job_id) ON DELETE CASCADE,
    CONSTRAINT uq_user_job_application UNIQUE (user_id, job_id),
    INDEX idx_app_status (status),
    INDEX idx_app_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =============================================================================
-- SEED DATA: GOVERNMENT SCHEMES
-- Verified official schemes checked against .gov.in / .nic.in / nirdpr.org.in
-- clearly separated from sample demonstration records.
-- =============================================================================
INSERT IGNORE INTO government_schemes
    (name, short_code, ministry, category, description, eligibility, benefits, how_to_apply, official_url, is_verified, data_source, last_verified_date, is_active)
VALUES
(
    'Mahatma Gandhi National Rural Employment Guarantee Act',
    'MGNREGA',
    'Ministry of Rural Development, Government of India',
    'Wage Employment',
    'A landmark statutory scheme guaranteeing livelihood security in rural areas by providing wage employment for unskilled manual work to every eligible rural household.',
    'Adult members of any rural household willing to do unskilled manual work. Must apply for a Job Card through the local Gram Panchayat.',
    'Guaranteed wage employment, unemployment allowance if work is not provided within 15 days of demand, creation of durable rural assets such as water conservation and rural roads.',
    'Submit an application (written or oral) to the local Gram Panchayat to obtain a Job Card, then request work allocation.',
    'https://nrega.nic.in/',
    1,
    'Verified Official Government Scheme',
    '2026-12-28',
    1
),
(
    'Pradhan Mantri Kaushal Vikas Yojana 4.0',
    'PMKVY 4.0',
    'Ministry of Skill Development and Entrepreneurship (MSDE)',
    'Skill Development',
    'Flagship skill certification scheme enabling Indian youth to take up industry-relevant, short-term skill training and Recognition of Prior Learning (RPL) for better livelihoods.',
    'Indian nationals (typically school/college dropouts or unemployed youth) meeting job-role criteria. Prior-experienced workers can enroll under RPL.',
    'Free short-duration skill training in high-demand sectors, industry-recognized certification via Skill India Digital Hub, and bridge courses for upskilling.',
    'Register online on the Skill India Digital Hub portal, select a nearby PMKVY training centre or course, and complete Aadhaar e-KYC.',
    'https://www.msde.gov.in/offerings/schemes-and-services/details/pradhan-mantri-kaushal-vikas-yojana-4-0-pmkvy-4-0-2021-ITO3ATMtQWa',
    1,
    'Verified Official Government Scheme',
    '2026-12-28',
    1
),
(
    'Deen Dayal Upadhyaya Grameen Kaushalya Yojana',
    'DDU-GKY',
    'Ministry of Rural Development, Government of India',
    'Skill & Placement',
    'Placement-linked skill development programme targeting poor rural youth, providing residential and non-residential training in trades with assured wage employment opportunities.',
    'Rural poor youth between 15 and 35 years (upper age limit relaxed up to 45 years for women, SC/ST, PVTGs, and persons with disabilities).',
    'Free skill training, uniform/study materials, lodging and boarding for residential courses, post-placement tracking support, and placement assistance.',
    'Register through the Kaushal Panjee / unified DDU-GKY portal or contact the District Rural Development Agency / State Rural Livelihood Mission.',
    'https://www.dord.gov.in/offerings/schemes-and-services/details/deen-dayal-upadhyaya-grameen-kaushalya-yojana-ddu-gky-wM2cTNtQWa',
    1,
    'Verified Official Government Scheme',
    '2026-12-28',
    1
),
(
    'Prime Minister Employment Generation Programme',
    'PMEGP',
    'Ministry of Micro, Small and Medium Enterprises (MSME)',
    'Self-Employment & Credit',
    'Credit-linked margin money subsidy programme implemented by KVIC, KVIBs, and District Industries Centres to establish new micro-enterprises in the non-farm sector.',
    'Any individual above 18 years of age. Minimum 8th standard pass required for projects above Rs. 10 lakh (manufacturing) or Rs. 5 lakh (service/business). Only new projects qualify.',
    'Margin money subsidy in rural areas: 25% for General Category and 35% for Special Category (SC/ST/OBC/Women/Minorities/Ex-Servicemen/Differently abled/NER/Hill areas). 2nd loan upgrade support also available.',
    'Apply online via the KVIC PMEGP portal or approach the District Industries Centre (DIC) / KVIB office for handholding support.',
    'https://www.msme.gov.in/offerings/schemes-and-services/details/prime-minister-employment-generation-programme-and-other-credit-support-schemes-1-MDMzETMtQWa',
    1,
    'Verified Official Government Scheme',
    '2026-12-28',
    1
),
(
    'Deendayal Antyodaya Yojana - National Rural Livelihoods Mission',
    'DAY-NRLM',
    'Ministry of Rural Development, Government of India',
    'Rural Livelihoods',
    'Also known as Aajeevika, DAY-NRLM mobilizes rural poor households (especially women) into Self-Help Groups (SHGs) to promote diversified livelihoods and sustainable enterprises.',
    'Rural poor households prioritized through Participatory Identification of Poor (PIP) and SECC data; open to forming or joining village Self-Help Groups.',
    'Community investment funds, revolving funds, bank credit linkage, SARAS Aajeevika market access, and livelihood support through Lakhpati Didi initiatives.',
    'Connect with your Gram Panchayat, Block Mission Management Unit, or State Rural Livelihood Mission (SRLM) to join a local SHG.',
    'https://aajeevika.gov.in/',
    1,
    'Verified Official Government Scheme',
    '2026-12-28',
    1
),
(
    'PM Vishwakarma Scheme',
    'PM-VISHWAKARMA',
    'Ministry of Micro, Small and Medium Enterprises / MSME (Listed on NCS)',
    'Artisan Support',
    'Central scheme launched on 17 September 2023 (FY 2023-24 to FY 2027-28, outlay Rs. 13,000 crore) providing end-to-end support to traditional artisans and craftspeople.',
    'Artisans/craftspeople working with hands and tools in covered trades; not a government employee or family member; normally no loan under PMEGP, PM SVANidhi, or MUDRA in the past 5 years.',
    'Recognition via PM Vishwakarma Certificate and ID card, skill training with Rs. 500/day stipend, modern toolkit support, collateral-free loans at 5% concessional interest, digital payment incentives, and branding/market access.',
    'Visit a Common Service Centre (CSC) with Aadhaar and bank details for biometric authentication, followed by three-stage Gram Panchayat, District, and Screening Committee verification.',
    'https://ncs.gov.in/pmVishwakarmaScheme',
    1,
    'Verified Official Government Scheme',
    '2026-12-28',
    1
),
(
    'Rural Self Employment Training Institutes',
    'RSETI',
    'Ministry of Rural Development (MoRD) & Partner Banks (via NIRDPR)',
    'Entrepreneurship Training',
    'Dedicated district-level training institutes established as a partnership between MoRD, State Governments, and partner banks to impart entrepreneurship and self-employment skills.',
    'Unemployed rural youth (primarily 18-45 years) interested in starting micro-enterprises or self-employment ventures in their district.',
    'Free hands-on training across 64 approved vocational & entrepreneurship programs, free food and accommodation during residential courses, and bank credit linkage support.',
    'Visit your district RSETI campus or enquire through the Lead District Bank / NIRDPR RSETI directory.',
    'https://nirdpr.org.in/rseti/',
    1,
    'Verified Official Government Scheme',
    '2026-12-28',
    1
),
(
    'e-Shram National Database for Unorganised Workers',
    'E-SHRAM',
    'Ministry of Labour and Employment, Government of India',
    'Worker Welfare',
    'National portal for registering unorganised sector workers, connecting them seamlessly with welfare schemes, skill initiatives, and job opportunities.',
    'Unorganised sector workers aged 16-59 years who are not members of EPFO or ESIC and not income tax payers.',
    'Free registration issuing a Universal Account Number (UAN) e-Shram card, unified access to government welfare schemes, apprenticeship links, and livelihood portals.',
    'Self-register free of cost on the official e-Shram portal using Aadhaar-linked mobile number, or visit the nearest Common Service Centre (CSC).',
    'https://eshram.gov.in/indexmain',
    1,
    'Verified Official Government Scheme',
    '2026-12-28',
    1
),
(
    'National Career Service Portal',
    'NCS',
    'Ministry of Labour and Employment, Government of India',
    'Employment Exchange',
    'One-stop national employment platform connecting job seekers, employers, skill providers, and career counsellors across rural and urban India.',
    'Any Indian citizen seeking employment, apprenticeship, career counselling, or vocational guidance; employers can also register vacancies.',
    'Free job matching, virtual/physical job fairs, career counselling centres, links to Skill India and e-Shram, and verified vacancy listings.',
    'Create a free job seeker profile at ncs.gov.in and browse verified openings by state, district, and qualification.',
    'https://ncs.gov.in/',
    1,
    'Verified Official Government Scheme',
    '2026-12-28',
    1
),
(
    'State Rural Digital Apprenticeship Demonstration Scheme',
    'DEMO-SRDA',
    'Sample Academic Department (Non-Official Demo)',
    'Skill & Placement',
    'Illustrative sample record created solely for MCA Information Retrieval project demonstration to show clear separation between verified official schemes and sample database entries.',
    'Sample criteria: Rural graduates or diploma holders interested in software development, digital literacy, or Python programming internships.',
    'Sample benefit: Illustrative stipend and rural digital hub mentoring. Do not treat as a live government scheme.',
    'Sample instructions: Managed internally inside this demonstration portal.',
    'https://www.skillindiadigital.gov.in/',
    0,
    'Sample Demonstration Record',
    NULL,
    1
);

-- =============================================================================
-- SEED DATA: SAMPLE JOB OPPORTUNITIES (Clearly tagged as Sample Records)
-- Designed to demonstrate Trie autocomplete ("soft", "sol", "pyth", "agri")
-- and Inverted Index multi-keyword search ("Python programming", "solar rural")
-- =============================================================================
INSERT IGNORE INTO jobs
    (job_id, title, company, category, location, salary_min, salary_max, employment_type, description, eligibility, skills_required, vacancies, deadline, priority_score, is_verified, data_source, is_active)
VALUES
(
    1, 'Software Developer', 'GramTech Digital Solutions', 'IT & Software', 'Coimbatore, Tamil Nadu',
    22000.00, 35000.00, 'Full-Time',
    'Build responsive web portals and rural service dashboards using Python programming, Flask, HTML, CSS, and MySQL. Mentorship provided for rural engineering graduates.',
    'MCA, B.E/B.Tech, B.Sc CS/IT or equivalent. Strong interest in Python programming and relational databases.',
    'Python, Flask, MySQL, HTML, CSS, JavaScript, Software Development',
    4, DATE_ADD(CURDATE(), INTERVAL 45 DAY), 94.00, 0, 'Sample Demonstration Record', 1
),
(
    2, 'Software Testing Engineer', 'Kaveri Rural Cloud Labs', 'IT & Software', 'Madurai, Tamil Nadu',
    18000.00, 28000.00, 'Full-Time',
    'Perform manual and automated software testing for e-governance and agricultural mobile apps. Includes writing test plans, Python pytest scripts, and defect tracking.',
    'Any CS/IT graduate or diploma holder with logical reasoning and basic software testing knowledge.',
    'Software Testing, QA, Python, Pytest, Bug Tracking, SQL',
    3, DATE_ADD(CURDATE(), INTERVAL 40 DAY), 88.50, 0, 'Sample Demonstration Record', 1
),
(
    3, 'Python Programming Trainee', 'BharatCode Village Hub', 'IT & Software', 'Salem, Tamil Nadu',
    12000.00, 18000.00, 'Apprenticeship',
    'Paid apprenticeship focused on Python programming fundamentals, data structures, Flask APIs, and rural data entry automation with full-time conversion opportunity.',
    'Final-year students or fresh graduates from rural colleges; basic computer literacy required.',
    'Python Programming, Data Structures, Algorithms, Flask, Git',
    6, DATE_ADD(CURDATE(), INTERVAL 30 DAY), 91.20, 0, 'Sample Demonstration Record', 1
),
(
    4, 'Solar Panel Technician', 'SuryaGram Energy Pvt Ltd', 'Renewable Energy', 'Erode, Tamil Nadu',
    15000.00, 24000.00, 'Full-Time',
    'Install, wire, inspect, and maintain rooftop solar PV panels and solar agricultural water pumps across district villages and panchayat buildings.',
    'ITI Electrical/Electronics or PMKVY Suryamitra certified candidates preferred. 10th pass with field experience accepted.',
    'Solar Installation, Electrical Wiring, Maintenance, Safety',
    8, DATE_ADD(CURDATE(), INTERVAL 35 DAY), 86.00, 0, 'Sample Demonstration Record', 1
),
(
    5, 'Agricultural Drone Operator', 'GreenHarvest AgriTech', 'Agriculture', 'Thanjavur, Tamil Nadu',
    20000.00, 32000.00, 'Contract',
    'Operate DGCA-aligned agricultural spraying and crop health monitoring drones for farmer producer organizations across Thanjavur delta villages.',
    '12th pass or Diploma in Agriculture/Mechanical with valid drone pilot certificate (or willingness to complete training).',
    'Drone Operation, Precision Agriculture, GPS Mapping, Crop Care',
    5, DATE_ADD(CURDATE(), INTERVAL 25 DAY), 89.40, 0, 'Sample Demonstration Record', 1
),
(
    6, 'Rural Banking Correspondent', 'JanSahay Financial Inclusion', 'Banking & Finance', 'Trichy, Tamil Nadu',
    14000.00, 22000.00, 'Full-Time',
    'Assist villagers with savings accounts, pension registration, micro-credit applications, DBT status checks, and digital UPI literacy at panchayat kiosks.',
    '12th pass or graduate with local language fluency and basic smartphone/laptop skills.',
    'Banking, Digital Payments, Customer Service, Accounting, Tally',
    10, DATE_ADD(CURDATE(), INTERVAL 50 DAY), 82.00, 0, 'Sample Demonstration Record', 1
),
(
    7, 'Healthcare Field Assistant', 'ArogyaSetu Rural Trust', 'Healthcare', 'Dindigul, Tamil Nadu',
    13000.00, 19500.00, 'Full-Time',
    'Coordinate maternal wellness camps, telemedicine kiosk operations, vaccination awareness, and patient record digitization across rural health sub-centres.',
    'ANM/GNM diploma, B.Sc Nursing, or 12th pass with healthcare assistant certification.',
    'Patient Care, Telemedicine, Digital Records, Community Outreach',
    5, DATE_ADD(CURDATE(), INTERVAL 20 DAY), 84.50, 0, 'Sample Demonstration Record', 1
),
(
    8, 'Handloom & Apparel Coordinator', 'VastraGram Women Collective', 'Textiles & Crafts', 'Kanchipuram, Tamil Nadu',
    12500.00, 20000.00, 'Full-Time',
    'Support SHG women artisans with quality checking, stitching batch schedules, e-commerce photo cataloging, and shipping dispatch for rural handloom goods.',
    '10th/12th pass with knowledge of tailoring, weaving, or cooperative store management.',
    'Tailoring, Handloom, Quality Check, Inventory, E-Commerce',
    4, DATE_ADD(CURDATE(), INTERVAL 42 DAY), 78.00, 0, 'Sample Demonstration Record', 1
),
(
    9, 'Dairy Farm Supervisor', 'KsheerMitra Cooperative', 'Agriculture', 'Namakkal, Tamil Nadu',
    16000.00, 25000.00, 'Full-Time',
    'Oversee daily milk collection, chilling unit hygiene, cattle feed scheduling, and digital fat-testing logbooks for village dairy cooperatives.',
    'Diploma in Dairy Technology, B.Sc Agriculture/Animal Husbandry, or 2 years dairy experience.',
    'Dairy Management, Quality Testing, Supply Chain, Record Keeping',
    3, DATE_ADD(CURDATE(), INTERVAL 38 DAY), 80.50, 0, 'Sample Demonstration Record', 1
),
(
    10, 'Village Grid Electrician', 'PowerLink Rural Services', 'Electrical & Maintenance', 'Tirunelveli, Tamil Nadu',
    14500.00, 23000.00, 'Full-Time',
    'Maintain street lights, panchayat water pumps, single-phase wiring, and smart meters in rural feeders while adhering to electrical safety norms.',
    'ITI Electrician or Wireman license with practical field troubleshooting skills.',
    'Electrical Maintenance, Fault Finding, Wiring, Safety Standards',
    7, DATE_ADD(CURDATE(), INTERVAL 28 DAY), 83.00, 0, 'Sample Demonstration Record', 1
),
(
    11, 'Food Processing Unit Operator', 'Annapurna Agro Foods', 'Manufacturing', 'Vellore, Tamil Nadu',
    13500.00, 21000.00, 'Full-Time',
    'Operate grain milling, millet packaging, and cold-storage monitoring machinery under FSSAI hygiene standards for rural farm-to-market products.',
    '10th/12th pass or Food Processing skill certificate; willing to work rotating shifts.',
    'Food Processing, Packaging, Hygiene Standards, Machine Operation',
    6, DATE_ADD(CURDATE(), INTERVAL 33 DAY), 76.50, 0, 'Sample Demonstration Record', 1
),
(
    12, 'CSC Digital Service Executive', 'SevaKendra Citizen Hub', 'IT & Software', 'Karur, Tamil Nadu',
    11500.00, 17500.00, 'Part-Time',
    'Help rural citizens apply online for certificates, e-Shram cards, PM Vishwakarma registrations, exam forms, and digital banking services.',
    '12th pass with typing speed (30 WPM), computer basics, and good communication.',
    'Digital Literacy, Data Entry, Customer Support, MS Office, e-Governance',
    8, DATE_ADD(CURDATE(), INTERVAL 48 DAY), 85.20, 0, 'Sample Demonstration Record', 1
);

-- =============================================================================
-- SEED DATA: SAMPLE SKILL DEVELOPMENT PROGRAMMES
-- Clearly labeled as Sample Demonstration Records
-- =============================================================================
INSERT IGNORE INTO training_programs
    (program_id, title, skill_name, training_centre, location, duration, mode, fees, description, eligibility, certification, official_link, start_date, is_verified, data_source, is_active)
VALUES
(
    1, 'Python Programming Fundamentals', 'Python Programming', 'Rural Digital Skill Hub', 'Coimbatore, Tamil Nadu',
    '12 Weeks', 'Hybrid', 'Free (Sample)',
    'Hands-on course covering Python programming, logic building, data structures, Flask web development, and MySQL database integration for rural youth.',
    '12th pass, Diploma, or Graduate from any discipline with basic computer knowledge.',
    'Certificate in Python Programming & Web Basics',
    'https://www.skillindiadigital.gov.in/', DATE_ADD(CURDATE(), INTERVAL 14 DAY), 0, 'Sample Demonstration Record', 1
),
(
    2, 'Software Testing & QA Bootcamp', 'Software Testing', 'Kaveri Tech Training Centre', 'Madurai, Tamil Nadu',
    '8 Weeks', 'Offline', 'Free (Sample)',
    'Practical software testing training covering test case design, manual QA workflows, defect tracking tools, SQL verification, and automated pytest fundamentals.',
    'Graduates or final-year CS/IT/BCA/MCA students.',
    'Certified Junior QA & Software Testing Specialist',
    'https://www.skillindiadigital.gov.in/', DATE_ADD(CURDATE(), INTERVAL 21 DAY), 0, 'Sample Demonstration Record', 1
),
(
    3, 'Software Development with Web & SQL', 'Software Development', 'GramTech Academy', 'Salem, Tamil Nadu',
    '16 Weeks', 'Hybrid', 'Free (Sample)',
    'Full-stack foundational course featuring HTML5, CSS3, Bootstrap, JavaScript, Python Flask, and MySQL project building tailored for rural employment readiness.',
    'Any degree/diploma holder interested in software development careers.',
    'Full-Stack Rural Software Developer Certificate',
    'https://www.skillindiadigital.gov.in/', DATE_ADD(CURDATE(), INTERVAL 10 DAY), 0, 'Sample Demonstration Record', 1
),
(
    4, 'Solar PV Installer & Maintenance', 'Solar Energy', 'SuryaMitra District Centre', 'Erode, Tamil Nadu',
    '10 Weeks', 'Offline', 'Free (Sample)',
    'Field-oriented training on solar panel mounting, inverter wiring, battery sizing, solar pump servicing, and electrical safety protocols.',
    '10th pass, ITI Electrician/Electronics, or rural youth aged 18-35.',
    'Solar PV Technician NSQF-Aligned Certificate (Demo)',
    'https://www.msde.gov.in/', DATE_ADD(CURDATE(), INTERVAL 18 DAY), 0, 'Sample Demonstration Record', 1
),
(
    5, 'Agricultural Drone Pilot & Mapping', 'Precision Agriculture', 'Delta AgriTech Institute', 'Thanjavur, Tamil Nadu',
    '6 Weeks', 'Offline', 'Rs. 1,500 (Sample)',
    'Flight simulator and live field training for agricultural spraying drones, flight planning, battery maintenance, and safe crop monitoring.',
    '12th pass with valid Aadhaar and age 18+.',
    'Agri-Drone Operator Readiness Certificate (Demo)',
    'https://www.dord.gov.in/', DATE_ADD(CURDATE(), INTERVAL 24 DAY), 0, 'Sample Demonstration Record', 1
),
(
    6, 'Tailoring, Apparel & SHG Enterprise', 'Apparel & Tailoring', 'District RSETI Model Wing', 'Kanchipuram, Tamil Nadu',
    '6 Weeks', 'Offline', 'Free (Sample)',
    'Hands-on sewing machine operation, garment drafting, embroidery, quality control, pricing, and digital cataloguing for rural women entrepreneurs.',
    'Rural youth and SHG women members aged 18-45.',
    'RSETI-Style Apparel Entrepreneurship Certificate (Demo)',
    'https://nirdpr.org.in/rseti/', DATE_ADD(CURDATE(), INTERVAL 12 DAY), 0, 'Sample Demonstration Record', 1
),
(
    7, 'Digital Banking & Tally Accounting', 'Financial Literacy', 'JanSahay Training Campus', 'Trichy, Tamil Nadu',
    '8 Weeks', 'Hybrid', 'Free (Sample)',
    'Covers bookkeeping, GST basics, Tally Prime, UPI/AEPS banking kiosk operations, and micro-enterprise loan documentation.',
    '12th pass or B.Com/BBA graduates from rural areas.',
    'Certified Rural Accounting & Banking Executive (Demo)',
    'https://www.skillindiadigital.gov.in/', DATE_ADD(CURDATE(), INTERVAL 15 DAY), 0, 'Sample Demonstration Record', 1
),
(
    8, 'Dairy Farming & Cooperative Management', 'Dairy Management', 'Namakkal Agri Skill Centre', 'Namakkal, Tamil Nadu',
    '4 Weeks', 'Offline', 'Free (Sample)',
    'Balanced cattle nutrition, clean milk production, fat testing equipment, silage preparation, and cooperative accounting essentials.',
    'Rural farmers, SHG members, and youth aged 18+.',
    'Dairy Entrepreneurship Certificate (Demo)',
    'https://aajeevika.gov.in/', DATE_ADD(CURDATE(), INTERVAL 19 DAY), 0, 'Sample Demonstration Record', 1
),
(
    9, 'Electrical Wiring & Motor Rewinding', 'Electrical Skills', 'Tirunelveli Vocational Hub', 'Tirunelveli, Tamil Nadu',
    '12 Weeks', 'Offline', 'Free (Sample)',
    'Domestic and agricultural wiring, circuit breakers, submersible pump motor repair, solar inverter troubleshooting, and PPE safety.',
    '8th/10th pass with interest in technical field work.',
    'Village Electrician Readiness Certificate (Demo)',
    'https://www.msde.gov.in/', DATE_ADD(CURDATE(), INTERVAL 26 DAY), 0, 'Sample Demonstration Record', 1
),
(
    10, 'Mobile Repair & Hardware Servicing', 'Electronics Repair', 'Karur Youth Skill Institute', 'Karur, Tamil Nadu',
    '8 Weeks', 'Offline', 'Free (Sample)',
    'Smartphone disassembly, soldering, display/battery replacement, software flashing, and small repair-shop entrepreneurship training.',
    '10th pass rural youth aged 18-35.',
    'Mobile Hardware Technician Certificate (Demo)',
    'https://nirdpr.org.in/rseti/', DATE_ADD(CURDATE(), INTERVAL 16 DAY), 0, 'Sample Demonstration Record', 1
);
