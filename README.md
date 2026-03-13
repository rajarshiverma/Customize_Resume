# AI-Powered Resume Customization System

> Automatically customize your resume for any job using AI, with semantic matching and intelligent content selection.

## 🎯 What This System Does

This system helps you land your dream job by:

1. **Parsing Your Resume** - Uses AI to extract structured data from any LaTeX resume format
2. **Finding Jobs** - Scrapes remote jobs from RemoteOK and company career pages
3. **Semantic Matching** - Uses AI to calculate how well jobs match your profile (0-100%)
4. **Auto-Generating Resumes** - Creates tailored resumes for high-match jobs (≥85%)
5. **Tracking Applications** - Maintains history of which resume was sent where

### Key Features

✅ **LLM-Based Parsing** - Works with ANY LaTeX template
✅ **Semantic Job Matching** - AI-powered similarity scoring
✅ **Semi-Automatic** - Auto-generates for ≥85% matches, saves 70-84% for review
✅ **PDF Generation** - Compiles LaTeX to PDF automatically
✅ **Smart Naming** - `YourName_1.pdf`, `YourName_2.pdf`, etc.
✅ **Application Tracking** - SQLite database tracks everything
✅ **Cost-Efficient** - ~$0.02 per resume generation

---

## 🚀 Quick Start

### Prerequisites

```bash
# Python 3.8+
python --version

# Install dependencies
pip install -r requirements.txt

# Optional: LaTeX for PDF generation
# Windows: Install MiKTeX from https://miktex.org/download
# macOS: Install MacTeX from https://www.tug.org/mactex/
# Linux: sudo apt-get install texlive-latex-base texlive-fonts-recommended
```

### Setup (One-Time)

1. **Clone and Configure**
```bash
cd Resume_mcp

# Create .env file with your API key
echo "AI_GEMINI_API_KEY=your_key_here" > .env
echo "AI_GEMINI_MODEL=gemini-2.5-flash" >> .env
```

2. **Add Your Resume**
```bash
# Place your LaTeX resume as resume.tex in the root directory
cp /path/to/your/resume.tex .
```

3. **Parse Your Resume**
```bash
python parse_with_llm.py
# Creates: data/resumes/master_resume.json
```

### Usage (3 Simple Steps)

#### Step 1: Add Job Description

```bash
# Save job description as text file
echo "Job description text..." > data/jobs/company_role.txt
```

#### Step 2: Generate Resume

```bash
python auto_customize_enhanced.py \
  --job data/jobs/company_role.txt \
  --company "CompanyName"
```

**Output:**
- `data/outputs/YourName_N.json` - Structured data
- `data/outputs/YourName_N.tex` - LaTeX source
- `data/outputs/YourName_N.pdf` - Ready to upload! ✨

#### Step 3: Track Applications

```bash
python view_tracker.py
```

---

## 📚 Core Commands

### Resume Generation

```bash
# Basic usage
python auto_customize_enhanced.py --job path/to/job.txt --company "Company"

# With custom role name
python auto_customize_enhanced.py --job job.txt --company "Google" --role "Senior ML Engineer"

# Reuse existing resume
python auto_customize_enhanced.py --job job.txt --company "Airtel" --reuse
```

### Job Discovery

```bash
# Scan RemoteOK for jobs
python job_discovery/job_monitor.py --scan

# Scan with specific keywords
python job_discovery/job_monitor.py --scan --keywords "GenAI" "LLM" "RAG"

# View statistics
python job_discovery/job_monitor.py --stats

# List high-match jobs (≥85%)
python job_discovery/job_monitor.py --list high

# List jobs for review (70-84%)
python job_discovery/job_monitor.py --list review
```

### Tracking

```bash
# View resume tracker
python view_tracker.py
```

---

## 🎨 How It Works

### Resume Customization Flow

```
Job Description + Master Resume → AI Analysis → Custom Content Selection
                                        ↓
                     Custom Summary + Best Experiences + Reordered Skills
                                        ↓
                            LaTeX Generation → PDF Compilation
```

### Job Discovery Flow

```
RemoteOK API → Jobs → Semantic Matching → Match Score (0-100%)
                ↓
         ≥85%: Auto-generate resume
         70-84%: Save for review
         <70%: Ignore
```

---

## 📂 Project Structure

```
Resume_mcp/
├── data/
│   ├── resumes/master_resume.json    # Your parsed resume
│   ├── jobs/*.txt                    # Job descriptions
│   ├── outputs/*.pdf                 # Generated resumes
│   ├── resume_tracker.json           # Application tracking
│   └── jobs_database.db              # Job discovery database
│
├── job_discovery/
│   ├── scrapers/                     # Job scrapers
│   ├── job_matcher.py                # Semantic matching
│   ├── job_storage.py                # Database
│   └── job_monitor.py                # Main orchestrator
│
├── src/                              # Core modules
├── parse_with_llm.py                 # Resume parser
├── auto_customize_enhanced.py        # Resume generator
└── view_tracker.py                   # Tracker viewer
```

---

## 💡 Examples

### Example 1: Generate Resume

```bash
python auto_customize_enhanced.py \
  --job data/jobs/google_ml.txt \
  --company "Google" \
  --role "Senior ML Engineer"

# Output: data/outputs/Rajarshi_Verma_3.pdf (Match: 88%)
```

### Example 2: Job Discovery

```bash
python job_discovery/job_monitor.py --scan \
  --keywords "GenAI" "LLM" "RAG"

# Output:
# Jobs discovered: 127
# High matches (≥85%): 3  ← Auto-generated!
# For review (70-84%): 8
```

---

## 🐛 Troubleshooting

### "pdflatex: command not found"
Install LaTeX (MiKTeX/MacTeX) or use Overleaf.

### "No jobs discovered"
Try broader keywords or check RemoteOK directly.

### "Match scores too low"
Your profile is specialized - apply directly to specialized companies.

---

## 💰 Cost

- Resume generation: ~$0.02 per job
- Job discovery: Free (RemoteOK API)
- Monthly estimate: ~$0.40/month

---

## 🎯 Tips

1. Keep `master_resume.json` updated
2. Review match scores (aim for 80%+)
3. Check generated PDFs before uploading
4. Track applications using the tracker
5. Run weekly scans to catch new jobs

---

For technical details, see [ARCHITECTURE.md](ARCHITECTURE.md).

**Built to help you land your dream job! 🚀**
