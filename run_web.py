"""
Launch Web Interface for AI Resume Customizer
"""

import uvicorn

if __name__ == "__main__":
    print("=" * 70)
    print("🚀 AI RESUME CUSTOMIZER - WEB INTERFACE")
    print("=" * 70)
    print()
    print("📍 Opening web interface at: http://localhost:8000")
    print()
    print("Features:")
    print("  ✨ Generate customized resumes")
    print("  📋 Track all applications")
    print("  🔍 Discover matching jobs")
    print()
    print("Press Ctrl+C to stop the server")
    print("=" * 70)
    print()

    uvicorn.run(
        "web.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
