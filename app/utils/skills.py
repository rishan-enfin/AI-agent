
# app/utils/skills.py

import re
from typing import List

# Expand anytime
COMMON_SKILLS = [
    "python",
    "java",
    "javascript",
    "typescript",
    "c++",
    "c#",
    "go",
    "rust",
    "php",

    "fastapi",
    "django",
    "flask",
    "spring boot",
    "node.js",
    "express.js",
    "react",
    "next.js",
    "angular",
    "vue",

    "sql",
    "mysql",
    "postgresql",
    "mongodb",
    "redis",
    "oracle",

    "aws",
    "azure",
    "gcp",
    "docker",
    "kubernetes",
    "terraform",
    "linux",
    "jenkins",
    "github actions",

    "pandas",
    "numpy",
    "scikit-learn",
    "tensorflow",
    "pytorch",
    "machine learning",
    "deep learning",

    "rest api",
    "graphql",
    "microservices",

    "git",
    "jira",
    "agile",
    "scrum"
]


def normalize_text(text: str) -> str:
    """
    Lowercase and collapse spaces.
    """
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_skills(text: str) -> List[str]:
    """
    Extract known skills from text.

    Simple keyword matching MVP.
    Can later replace with:
    - spaCy NER
    - LLM extraction
    - embeddings
    """

    normalized = normalize_text(text)

    found = []

    for skill in COMMON_SKILLS:
        pattern = r"\b" + re.escape(skill.lower()) + r"\b"

        if re.search(pattern, normalized):
            found.append(skill.title())

    # Remove duplicates while preserving order
    unique = list(dict.fromkeys(found))

    return unique


def match_skills(
    source_skills: List[str],
    target_skills: List[str]
) -> dict:
    """
    Compare two skill lists.

    Example:
    Resume vs Job skills
    """

    source_set = {item.lower() for item in source_skills}
    target_set = {item.lower() for item in target_skills}

    matched = [
        skill for skill in target_skills
        if skill.lower() in source_set
    ]

    missing = [
        skill for skill in target_skills
        if skill.lower() not in source_set
    ]

    score = (
        round((len(matched) / len(target_skills)) * 100, 2)
        if target_skills else 0.0
    )

    return {
        "matched_skills": matched,
        "missing_skills": missing,
        "skill_score": score
    }
