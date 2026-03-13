"""
Semantic Job Matching System

Uses sentence-transformers to calculate semantic similarity between
your resume and job descriptions.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Tuple
import numpy as np
from sentence_transformers import SentenceTransformer, util

logger = logging.getLogger(__name__)


class JobMatcher:
    """
    Semantic matching between resume and job descriptions.

    Uses sentence-transformers for semantic similarity and
    keyword matching for skill overlap.
    """

    def __init__(
        self,
        master_resume_path: Path = Path("data/resumes/master_resume.json"),
        model_name: str = "all-MiniLM-L6-v2"
    ):
        """
        Initialize the job matcher.

        Args:
            master_resume_path: Path to master resume JSON
            model_name: Sentence transformer model to use
        """
        self.master_resume_path = Path(master_resume_path)
        self.resume_data = self._load_resume()

        # Load sentence transformer model
        logger.info(f"Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)

        # Precompute resume embeddings
        self.resume_embedding = self._compute_resume_embedding()
        logger.info("Job matcher initialized")

    def _load_resume(self) -> Dict:
        """Load master resume."""
        with open(self.master_resume_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _compute_resume_embedding(self) -> np.ndarray:
        """
        Compute semantic embedding for the entire resume.

        Combines:
        - Summary
        - All experience descriptions
        - All project descriptions
        - Skills
        """
        text_components = []

        # Add summary
        summary = self.resume_data['personal_info'].get('summary', '')
        if summary:
            text_components.append(summary)

        # Add experiences
        for exp in self.resume_data.get('experiences', []):
            for bullet in exp.get('bullet_points', []):
                text_components.append(bullet['text'])

        # Add projects
        for proj in self.resume_data.get('projects', []):
            for bullet in proj.get('bullet_points', []):
                text_components.append(bullet['text'])

        # Add skills
        for category in self.resume_data.get('skills', []):
            skills = [s['name'] for s in category.get('skills', [])]
            text_components.append(f"{category['category']}: {', '.join(skills)}")

        # Combine and embed
        resume_text = " ".join(text_components)
        embedding = self.model.encode(resume_text, convert_to_tensor=True)

        logger.info(f"Computed resume embedding from {len(text_components)} components")
        return embedding

    def _extract_skills(self) -> List[str]:
        """Extract all skills from resume."""
        skills = []
        for category in self.resume_data.get('skills', []):
            for skill in category.get('skills', []):
                skills.append(skill['name'].lower())
        return skills

    def _extract_keywords(self) -> List[str]:
        """Extract all keywords from experiences and projects."""
        keywords = set()

        for exp in self.resume_data.get('experiences', []):
            keywords.update(exp.get('keywords', []))
            for bullet in exp.get('bullet_points', []):
                keywords.update(bullet.get('keywords', []))

        for proj in self.resume_data.get('projects', []):
            for bullet in proj.get('bullet_points', []):
                keywords.update(bullet.get('keywords', []))

        return [k.lower() for k in keywords]

    def calculate_match(self, job_description: str, job_title: str = "") -> Dict:
        """
        Calculate match score between resume and job.

        Returns:
            Dict with:
            - overall_score: 0.0-1.0
            - semantic_score: Semantic similarity
            - skill_score: Skill overlap
            - keyword_score: Keyword overlap
            - matched_skills: List of matched skills
            - matched_keywords: List of matched keywords
        """
        # Compute job embedding
        job_text = f"{job_title} {job_description}"
        job_embedding = self.model.encode(job_text, convert_to_tensor=True)

        # Calculate semantic similarity
        semantic_score = float(util.cos_sim(self.resume_embedding, job_embedding)[0][0])

        # Extract skills and keywords
        resume_skills = set(self._extract_skills())
        resume_keywords = set(self._extract_keywords())

        # Find matches in job description
        job_lower = job_description.lower()
        job_title_lower = job_title.lower()
        job_combined = f"{job_title_lower} {job_lower}"

        matched_skills = [s for s in resume_skills if s in job_combined]
        matched_keywords = [k for k in resume_keywords if k in job_combined]

        # Calculate skill score
        skill_score = len(matched_skills) / max(len(resume_skills), 1)

        # Calculate keyword score
        keyword_score = len(matched_keywords) / max(len(resume_keywords), 1) if resume_keywords else 0

        # Weighted overall score
        # Semantic: 60%, Skills: 30%, Keywords: 10%
        overall_score = (
            semantic_score * 0.6 +
            skill_score * 0.3 +
            keyword_score * 0.1
        )

        return {
            'overall_score': round(overall_score, 3),
            'semantic_score': round(semantic_score, 3),
            'skill_score': round(skill_score, 3),
            'keyword_score': round(keyword_score, 3),
            'matched_skills': sorted(matched_skills),
            'matched_keywords': sorted(matched_keywords)[:20]  # Top 20
        }

    def classify_match(self, match_score: float) -> Tuple[str, str]:
        """
        Classify match score into action category.

        Returns:
            Tuple[category, action]
            - category: 'high', 'medium', 'low'
            - action: 'auto_generate', 'for_review', 'ignored'
        """
        if match_score >= 0.85:
            return ('high', 'auto_generate')
        elif match_score >= 0.70:
            return ('medium', 'for_review')
        else:
            return ('low', 'ignored')

    def explain_match(self, match_result: Dict) -> str:
        """Format match explanation for display."""
        lines = []

        score = match_result['overall_score']
        category, action = self.classify_match(score)

        lines.append(f"Overall Match: {score*100:.0f}%")
        lines.append(f"Category: {category.upper()}")
        lines.append(f"Action: {action.replace('_', ' ').title()}")
        lines.append("")
        lines.append("Breakdown:")
        lines.append(f"  Semantic Similarity: {match_result['semantic_score']*100:.0f}%")
        lines.append(f"  Skill Match: {match_result['skill_score']*100:.0f}%")
        lines.append(f"  Keyword Match: {match_result['keyword_score']*100:.0f}%")

        if match_result['matched_skills']:
            lines.append("")
            lines.append(f"Matched Skills ({len(match_result['matched_skills'])}):")
            for skill in match_result['matched_skills'][:10]:
                lines.append(f"  - {skill}")
            if len(match_result['matched_skills']) > 10:
                lines.append(f"  ... and {len(match_result['matched_skills']) - 10} more")

        return "\n".join(lines)


if __name__ == "__main__":
    # Test the matcher
    matcher = JobMatcher()

    test_job = """
    Senior GenAI Engineer

    We're looking for a Senior GenAI Engineer to build production-grade AI systems.

    Requirements:
    - 5+ years of experience in AI/ML
    - Strong expertise in RAG (Retrieval Augmented Generation)
    - Experience with Agentic AI frameworks
    - Python, AWS, Docker, Kubernetes
    - LangGraph, LangChain experience
    - Production ML systems
    """

    result = matcher.calculate_match(test_job, "Senior GenAI Engineer")
    print(matcher.explain_match(result))
