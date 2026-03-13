# Web Interface Guide

## 🌐 Quick Start

### 1. Start the Web Server

```bash
python run_web.py
```

### 2. Open Browser

Navigate to: **http://localhost:8000**

### 3. Use the Interface

#### Generate Resume
1. Go to home page (/)
2. Enter company name and job title
3. Paste job description
4. Click "Generate Resume"
5. Download the PDF!

#### Track Applications
1. Go to "Tracker" tab
2. View all generated resumes
3. See match scores
4. Download any resume

#### Discover Jobs
1. Go to "Jobs" tab
2. Click "Scan for Jobs"
3. View matching opportunities
4. Apply to high-match jobs

---

## 📂 Pages

### Home (/) - Generate Resume
- **Input:** Company, Role, Job Description
- **Output:** Customized PDF resume
- **Features:**
  - Shows your master resume info
  - Real-time generation
  - Match score display
  - Instant download

### Tracker (/tracker) - View Applications
- **Display:** All generated resumes
- **Info:** Company, role, match score, date
- **Actions:** Download PDF
- **Sorting:** Most recent first

### Jobs (/jobs) - Job Discovery
- **Statistics:** Total, high, medium, low matches
- **Actions:** Scan for new jobs
- **Display:** Jobs with ≥70% match
- **Links:** View job postings

---

## 🎨 Features

### Smart Resume Generation
- AI analyzes job requirements
- Selects best experiences
- Reorders skills by relevance
- Writes custom summary
- Generates PDF automatically

### Application Tracking
- Every resume tracked
- Company-resume mapping
- Match score history
- Easy download access

### Job Discovery
- Scans RemoteOK API
- Semantic matching (AI-powered)
- Auto-generates for ≥85% matches
- Saves 70-84% for review

---

## ⚙️ Configuration

### Port Change

Edit `run_web.py`:
```python
uvicorn.run("web.app:app", port=3000)  # Change port
```

### Host Change (External Access)

```python
uvicorn.run("web.app:app", host="0.0.0.0")  # Allow external
```

---

## 🐛 Troubleshooting

### "Address already in use"
**Solution:** Another app is using port 8000
```bash
# Windows
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Linux/Mac
lsof -i :8000
kill -9 <PID>
```

### "Master resume not found"
**Solution:** Parse your resume first
```bash
python parse_with_llm.py
```

### PDF download fails
**Solution:** Check LaTeX is installed
```bash
# Or manually compile
cd data/outputs
pdflatex YourName_N.tex
```

---

## 🚀 Production Deployment

### Option 1: Local Network

```bash
python run_web.py
# Access from: http://YOUR_IP:8000
```

### Option 2: Cloud Deployment

```bash
# Install gunicorn
pip install gunicorn

# Run production server
gunicorn web.app:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### Option 3: Docker (Future)

```dockerfile
FROM python:3.11
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
CMD ["python", "run_web.py"]
```

---

## 📱 Mobile Friendly

The interface is fully responsive:
- ✅ Mobile browsers
- ✅ Tablets
- ✅ Desktop

---

## 🔒 Security Notes

1. **Local Use Only:** Not hardened for public internet
2. **API Keys:** Keep .env file secure
3. **File Access:** Limited to data/ directory
4. **No Authentication:** Add if deploying publicly

---

## 💡 Tips

1. **Bookmark it:** Add http://localhost:8000 to bookmarks
2. **Keep it running:** Leave server running while job hunting
3. **Quick access:** Create desktop shortcut to run_web.py
4. **Batch generate:** Open multiple tabs for different companies

---

## 📊 API Endpoints

For advanced users, direct API access:

```bash
# Generate resume
curl -X POST http://localhost:8000/api/generate \
  -F "company=Google" \
  -F "role=ML Engineer" \
  -F "job_description=..."

# Get tracker
curl http://localhost:8000/api/tracker

# Download resume
curl http://localhost:8000/api/download/YourName_1.pdf -o resume.pdf

# Scan jobs
curl -X POST http://localhost:8000/api/scan-jobs
```

---

**Enjoy the web interface! 🎉**
