# System Architecture

> Technical implementation details of the AI-Powered Resume Customization System

## 🏗️ System Overview

The system consists of three main subsystems:

1. **Resume Parsing & Customization** - Extract and tailor resume content
2. **Job Discovery & Matching** - Find and score job opportunities
3. **Tracking & Storage** - Maintain application history

## 📦 Components

### 1. Resume Parsing (`parse_with_llm.py`)

**Flow:**
```
resume.tex → Gemini AI → master_resume.json
```

**Technology:** Gemini AI for intelligent parsing (works with any LaTeX template)

### 2. Resume Customization (`auto_customize_enhanced.py`)

**Flow:**
```
Job Description + Master Resume
    ↓
AI Content Selection
    ↓
LaTeX Generation
    ↓
PDF Compilation
```

**Features:**
- Custom summary generation
- Experience filtering (2-3 most relevant)
- Bullet point selection (4-5 per role)
- Skill reordering
- Template preservation

### 3. Job Discovery (`job_discovery/`)

**Components:**
- **RemoteOK Scraper:** Public API, ~100 jobs
- **Agentic Scraper:** AI-powered career page scraping
- **Job Matcher:** Semantic similarity (sentence-transformers)
- **Job Storage:** SQLite database

**Matching Algorithm:**
```
Match Score = 0.60 * Semantic + 0.30 * Skills + 0.10 * Keywords
```

**Thresholds:**
- ≥85%: Auto-generate resume
- 70-84%: Save for review
- <70%: Ignore

### 4. Tracking

**Resume Tracker** (`resume_tracker.json`):
```json
{
  "YourName_N.pdf": {
    "company": "...",
    "match_score": 0.92,
    "created_at": "..."
  }
}
```

**Job Database** (`jobs_database.db`):
- Jobs table: All discovered jobs
- Applications table: Generated resumes
- Job skills table: Extracted keywords

---

## 🔄 Data Flow

### Resume Generation

```
1. Load master_resume.json
2. Analyze job with Gemini
3. Select best content (AI)
4. Build customized JSON
5. Generate LaTeX
6. Compile PDF
7. Update tracker
```

### Job Discovery

```
1. Scrape RemoteOK API
2. Calculate match scores
3. Store in database
4. Auto-generate for ≥85%
5. Save 70-84% for review
```

---

## 🔌 APIs & Technologies

### Google Gemini API
- **Model:** gemini-2.5-flash
- **Cost:** ~$0.02 per resume
- **Usage:** Content selection, parsing

### Sentence Transformers
- **Model:** all-MiniLM-L6-v2
- **Purpose:** Semantic similarity
- **Runs:** Locally (no API)

### RemoteOK API
- **Endpoint:** https://remoteok.com/api
- **Type:** Public, free
- **Returns:** ~100 jobs per request

---

## 📁 Database Schema

### jobs table
```sql
CREATE TABLE jobs (
    id TEXT PRIMARY KEY,
    company TEXT,
    title TEXT,
    description TEXT,
    match_score REAL,
    status TEXT,  -- pending, auto_generated, for_review
    url TEXT
);
```

### applications table
```sql
CREATE TABLE applications (
    id INTEGER PRIMARY KEY,
    job_id TEXT,
    resume_file TEXT,
    generated_at TEXT
);
```

---

## 🔒 Security

- All data stored locally
- API keys in .env (gitignored)
- No cloud storage
- Respects robots.txt
- Rate limiting (2s delays)

---

## 🚀 Performance

### Timings
- Resume parsing: ~5s
- Resume generation: ~10s
- Job scan (100 jobs): ~60s
- PDF compilation: ~2s

### Optimizations
- Resume embeddings computed once
- Semantic model cached
- Batch job matching

---

## 🐛 Error Handling

### Common Issues
1. **API Key Missing:** Check .env file
2. **LaTeX Not Installed:** Use Overleaf or install MiKTeX
3. **Low Match Scores:** Profile too specialized (expected)
4. **Rate Limits:** Wait 60s between scans

### Logging
```
logs/app.log - Detailed application logs
Console - User-friendly output
```

---

## 🔮 Future Enhancements

1. Web interface
2. Multi-format support (Word, PDF parsing)
3. LinkedIn integration
4. Cover letter generation
5. Interview preparation
6. Application tracking dashboard

---

**For user guide, see [README.md](README.md)**
