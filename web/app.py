"""
Web Interface for AI Resume Customizer
FastAPI backend
"""

import sys
import json
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.resume_tracker import ResumeTracker

# Initialize FastAPI app
app = FastAPI(title="AI Resume Customizer")

# Mount static files and templates
app.mount("/static", StaticFiles(directory="web/static"), name="static")
templates = Jinja2Templates(directory="web/templates")

# Initialize tracker
tracker = ResumeTracker(Path("data/resume_tracker.json"))


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Main page - Generate resume"""
    # Check if master resume exists
    master_resume_exists = Path("data/resumes/master_resume.json").exists()

    # Load master resume info if exists
    resume_info = None
    if master_resume_exists:
        with open("data/resumes/master_resume.json", "r", encoding="utf-8") as f:
            master = json.load(f)
            resume_info = {
                "name": master["personal_info"]["name"],
                "title": master["personal_info"]["title"],
                "experiences": len(master.get("experiences", [])),
                "projects": len(master.get("projects", [])),
                "skills": len(master.get("skills", []))
            }

    return templates.TemplateResponse("index.html", {
        "request": request,
        "master_resume_exists": master_resume_exists,
        "resume_info": resume_info
    })


@app.post("/api/generate")
async def generate_resume(
    company: str = Form(...),
    role: str = Form(...),
    job_description: str = Form(...)
):
    """Generate customized resume"""
    try:
        # Save job description
        job_id = f"{company.lower().replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        job_file = Path(f"data/jobs/{job_id}.txt")
        job_file.parent.mkdir(parents=True, exist_ok=True)

        with open(job_file, "w", encoding="utf-8") as f:
            f.write(f"Company: {company}\n")
            f.write(f"Role: {role}\n\n")
            f.write(job_description)

        # Run auto_customize_enhanced.py
        result = subprocess.run([
            sys.executable,
            "auto_customize_enhanced.py",
            "--job", str(job_file),
            "--company", company,
            "--role", role
        ], capture_output=True, text=True, cwd=Path.cwd())

        if result.returncode != 0:
            return JSONResponse({
                "success": False,
                "error": f"Generation failed: {result.stderr}"
            }, status_code=500)

        # Get the generated resume filename
        resume_file = tracker.find_resume_for_company(company)

        # Parse output for match score
        match_score = None
        for line in result.stdout.split('\n'):
            if 'Match:' in line:
                try:
                    match_score = int(line.split('Match:')[1].strip().replace('%', ''))
                except:
                    pass

        return JSONResponse({
            "success": True,
            "resume_file": resume_file,
            "match_score": match_score,
            "message": f"Resume generated successfully: {resume_file}"
        })

    except Exception as e:
        return JSONResponse({
            "success": False,
            "error": str(e)
        }, status_code=500)


@app.get("/api/tracker")
async def get_tracker():
    """Get all tracked resumes"""
    resumes = tracker.list_all_resumes()
    return JSONResponse({
        "success": True,
        "resumes": sorted(resumes, key=lambda x: x['created_at'], reverse=True)
    })


@app.get("/tracker", response_class=HTMLResponse)
async def tracker_page(request: Request):
    """Resume tracker page"""
    resumes = tracker.list_all_resumes()
    return templates.TemplateResponse("tracker.html", {
        "request": request,
        "resumes": sorted(resumes, key=lambda x: x['created_at'], reverse=True)
    })


@app.get("/api/download/{filename}")
async def download_resume(filename: str):
    """Download generated resume"""
    file_path = Path(f"data/outputs/{filename}")

    if not file_path.exists():
        return JSONResponse({
            "success": False,
            "error": "File not found"
        }, status_code=404)

    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/pdf"
    )


@app.get("/jobs", response_class=HTMLResponse)
async def jobs_page(request: Request):
    """Job discovery page"""
    import sqlite3

    # Get job statistics
    db_path = Path("data/jobs_database.db")
    stats = {"total": 0, "high": 0, "medium": 0, "low": 0}
    recent_jobs = []

    if db_path.exists():
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Get statistics
        cursor.execute("SELECT COUNT(*) FROM jobs")
        stats["total"] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM jobs WHERE match_score >= 0.85")
        stats["high"] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM jobs WHERE match_score >= 0.70 AND match_score < 0.85")
        stats["medium"] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM jobs WHERE match_score < 0.70")
        stats["low"] = cursor.fetchone()[0]

        # Get recent high-match jobs
        cursor.execute("""
            SELECT company, title, CAST(match_score*100 AS INT) as match, url
            FROM jobs
            WHERE match_score >= 0.70
            ORDER BY match_score DESC
            LIMIT 20
        """)

        for row in cursor.fetchall():
            recent_jobs.append({
                "company": row[0],
                "title": row[1],
                "match": row[2],
                "url": row[3]
            })

        conn.close()

    return templates.TemplateResponse("jobs.html", {
        "request": request,
        "stats": stats,
        "jobs": recent_jobs
    })


@app.post("/api/scan-jobs")
async def scan_jobs():
    """Trigger job discovery scan"""
    try:
        result = subprocess.run([
            sys.executable,
            "job_discovery/job_monitor.py",
            "--scan"
        ], capture_output=True, text=True, cwd=Path.cwd(), timeout=120)

        # Parse output for statistics
        stats = {}
        for line in result.stdout.split('\n'):
            if 'Jobs discovered:' in line:
                stats['discovered'] = int(line.split(':')[1].strip())
            elif 'High matches' in line:
                stats['high'] = int(line.split(':')[1].strip())
            elif 'For review' in line:
                stats['review'] = int(line.split(':')[1].strip())

        return JSONResponse({
            "success": True,
            "stats": stats,
            "message": "Job scan completed"
        })

    except subprocess.TimeoutExpired:
        return JSONResponse({
            "success": False,
            "error": "Scan timed out (>2 minutes)"
        }, status_code=500)
    except Exception as e:
        return JSONResponse({
            "success": False,
            "error": str(e)
        }, status_code=500)


if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting AI Resume Customizer Web Interface...")
    print("📍 Open http://localhost:8000 in your browser")
    uvicorn.run(app, host="0.0.0.0", port=8000)
