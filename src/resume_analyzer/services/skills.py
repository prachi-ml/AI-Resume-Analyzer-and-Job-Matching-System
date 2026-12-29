"""Configurable skill catalog and normalization helpers."""

from __future__ import annotations

import re
from dataclasses import dataclass
@dataclass(frozen=True, slots=True)
class SkillCatalog:
    aliases: dict[str, tuple[str, ...]]

    def canonicalize(self, alias: str) -> str:
        cleaned = re.sub(r"\s+", " ", alias.strip()).lower()
        cleaned = cleaned.replace("_", "-")
        for canonical, aliases in self.aliases.items():
            if cleaned == canonical.lower() or cleaned in {
                candidate.lower() for candidate in aliases
            }:
                return canonical
        return re.sub(r"\s+", " ", alias.strip())

    def canonical_name(self, alias: str) -> str | None:
        cleaned = re.sub(r"\s+", " ", alias.strip()).lower().replace("_", "-")
        for canonical, aliases in self.aliases.items():
            if cleaned == canonical.lower() or cleaned in {
                candidate.lower().replace("_", "-") for candidate in aliases
            }:
                return canonical
        return None

    def alias_patterns(self) -> dict[str, tuple[str, ...]]:
        patterns: dict[str, tuple[str, ...]] = {}
        for canonical, aliases in self.aliases.items():
            names = (canonical, *aliases)
            patterns[canonical] = tuple(
                dict.fromkeys(name for name in names if name.strip())
            )
        return patterns


DEFAULT_SKILL_CATALOG = SkillCatalog(
    aliases={
        "Python": ("py",),
        "C": (),
        "C++": ("cpp", "c plus plus"),
        "C#": ("c sharp",),
        "Java": (),
        "JavaScript": ("js", "ecmascript"),
        "TypeScript": ("ts",),
        "Go": ("golang",),
        "Rust": (),
        "R": (),
        "SQL": ("structured query language",),
        "PostgreSQL": ("postgres", "psql"),
        "MySQL": (),
        "SQLite": (),
        "MongoDB": ("mongo",),
        "Redis": (),
        "Pandas": (),
        "NumPy": ("numpy",),
        "scikit-learn": ("sklearn", "scikit learn"),
        "PyTorch": ("pytorch", "torch"),
        "TensorFlow": ("tensorflow", "tf"),
        "Keras": (),
        "XGBoost": ("xg boost", "xgboost"),
        "spaCy": ("spacy",),
        "NLTK": (),
        "Hugging Face": ("huggingface", "transformers"),
        "Machine Learning": ("ml", "machine-learning"),
        "Deep Learning": ("dl", "deep-learning"),
        "Artificial Intelligence": ("ai", "artificial-intelligence"),
        "Natural Language Processing": ("nlp", "natural-language-processing"),
        "Computer Vision": ("cv", "computer-vision"),
        "FastAPI": ("fast api",),
        "Flask": (),
        "Django": (),
        "Streamlit": (),
        "React": (),
        "Node.js": ("nodejs", "node"),
        "Spring": ("spring boot", "springboot"),
        ".NET": ("dotnet", ".net"),
        "Docker": (),
        "Kubernetes": ("k8s",),
        "Git": (),
        "GitHub": (),
        "GitLab": (),
        "AWS": ("amazon web services",),
        "Azure": ("microsoft azure",),
        "GCP": ("google cloud", "google cloud platform"),
        "Linux": (),
        "Postman": (),
        "Apache Airflow": ("airflow",),
        "Apache Spark": ("spark",),
        "Hadoop": (),
        "Jupyter": ("jupyter notebook",),
        "Tableau": (),
        "Power BI": ("powerbi",),
    }
)


