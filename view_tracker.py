"""
View Resume Tracker

Shows all tracked resumes and which companies they were sent to.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from utils.resume_tracker import ResumeTracker, format_tracker_display


def main():
    tracker_file = Path("data/resume_tracker.json")

    if not tracker_file.exists():
        print("No resumes tracked yet.")
        print("Run auto_customize_enhanced.py to generate your first resume.")
        return

    tracker = ResumeTracker(tracker_file)
    print(format_tracker_display(tracker))


if __name__ == "__main__":
    main()
