from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

# category -> {skill: aliases}. the skill name itself is always matched too
TAXONOMY: dict[str, dict[str, list[str]]] = {
    "language": {
        "Python": [],
        "JavaScript": ["js", "es6", "ecmascript"],
        "TypeScript": ["ts"],
        "Java": [],
        "C#": ["c sharp", "csharp"],
        "C++": ["cpp"],
        "C": ["ansi c", "c programming", "c language"],
        "Go": ["golang"],
        "Rust": [],
        "R": ["r programming", "r language", "rstudio"],
        "Scala": [],
        "Kotlin": [],
        "Swift": [],
        "PHP": [],
        "Ruby": [],
        "SQL": [],
        "Bash": ["shell scripting", "shell script"],
        "MATLAB": [],
        "Dart": [],
        "Perl": [],
        "Lua": [],
        "Haskell": [],
        "Elixir": [],
        "Solidity": [],
    },
    "ml": {
        "Machine Learning": ["ml", "machine-learning"],
        "Deep Learning": ["dl", "deep-learning", "neural networks", "neural network"],
        "NLP": ["natural language processing", "text mining"],
        "Computer Vision": ["cv", "image recognition", "object detection", "image classification"],
        "LLMs": ["llm", "large language models", "large language model", "generative ai", "genai", "gen ai"],
        "RAG": ["retrieval augmented generation", "retrieval-augmented generation"],
        "Prompt Engineering": ["prompt design"],
        "Fine-tuning": ["fine tuning", "finetuning", "fine-tune", "fine tune", "lora", "peft"],
        "Reinforcement Learning": ["rl"],
        "Recommender Systems": ["recommendation systems", "recommendation engine", "recommender system"],
        "Time Series": ["forecasting", "time-series"],
        "MLOps": ["ml ops", "model deployment", "model serving", "model monitoring"],
        "Statistics": ["statistical analysis", "statistical modeling", "hypothesis testing", "a/b testing"],
        "Feature Engineering": [],
        "Embeddings": ["vector embeddings", "semantic search", "vector search"],
        "Data Science": ["data scientist"],
        "AI Agents": ["ai agent", "agentic", "llm agents", "multi-agent", "multi agent systems"],
        "Speech Recognition": ["asr", "speech-to-text", "speech to text"],
        "Anomaly Detection": ["outlier detection", "fraud detection"],
    },
    "ml_tool": {
        "PyTorch": ["torch"],
        "TensorFlow": ["tf", "tensorflow 2"],
        "Keras": [],
        "scikit-learn": ["sklearn", "scikit learn"],
        "Hugging Face": ["huggingface", "transformers", "hugging face transformers"],
        "LangChain": [],
        "LlamaIndex": ["llama index", "llama-index"],
        "OpenAI API": ["openai", "gpt-4", "chatgpt api"],
        "XGBoost": ["lightgbm", "catboost", "gradient boosting"],
        "OpenCV": [],
        "spaCy": ["spacy"],
        "MLflow": [],
        "Vector Databases": ["vector database", "vector db", "pinecone", "faiss", "chroma", "chromadb", "weaviate", "qdrant", "pgvector"],
        "Jupyter": ["jupyter notebook", "jupyter notebooks", "jupyterlab"],
        "JAX": [],
        "ONNX": ["onnx runtime"],
        "Weights & Biases": ["wandb", "w&b"],
        "Anthropic API": ["anthropic", "claude api"],
        "vLLM": [],
        "DVC": ["data version control"],
    },
    "data": {
        "Pandas": [],
        "NumPy": ["numpy"],
        "Matplotlib": ["seaborn", "plotly"],
        "Spark": ["pyspark", "apache spark"],
        "Data Analysis": ["data analytics", "exploratory data analysis", "eda"],
        "Data Visualization": ["data visualisation", "dashboards", "dashboarding"],
        "Power BI": ["powerbi"],
        "Tableau": [],
        "Excel": ["microsoft excel", "spreadsheets"],
        "ETL": ["data pipelines", "data pipeline", "elt"],
        "Airflow": ["apache airflow"],
        "dbt": [],
        "Kafka": ["apache kafka"],
        "Data Warehousing": ["data warehouse", "snowflake", "bigquery", "redshift"],
        "Polars": [],
        "Hadoop": ["hdfs", "hive"],
        "Databricks": [],
        "Flink": ["apache flink"],
        "Looker": ["looker studio"],
        "Data Modeling": ["data modelling", "dimensional modeling", "dimensional modelling"],
        "Data Cleaning": ["data cleansing", "data wrangling", "data preprocessing"],
    },
    "database": {
        "PostgreSQL": ["postgres", "postgresql"],
        "MySQL": [],
        "SQL Server": ["mssql", "microsoft sql server", "t-sql", "tsql"],
        "MongoDB": ["mongo"],
        "Redis": [],
        "SQLite": [],
        "Firebase": ["firestore"],
        "NoSQL": ["dynamodb", "cassandra"],
        "Elasticsearch": ["elastic search", "opensearch"],
        "Oracle": ["oracle database", "oracle db", "pl/sql", "plsql"],
        "Neo4j": ["graph database", "graph databases"],
        "Supabase": [],
    },
    "cloud": {
        "AWS": ["amazon web services", "ec2", "s3", "lambda", "sagemaker"],
        "Azure": ["microsoft azure", "azure ml", "azure machine learning", "azure openai"],
        "GCP": ["google cloud", "google cloud platform", "vertex ai"],
        "Docker": ["containers", "containerization", "containerisation", "containerised", "containerized"],
        "Kubernetes": ["k8s"],
        "Terraform": ["infrastructure as code", "iac"],
        "CI/CD": ["ci cd", "continuous integration", "continuous delivery", "continuous deployment", "github actions", "gitlab ci", "jenkins", "azure devops"],
        "Linux": ["unix"],
        "Serverless": [],
        "Helm": ["helm charts", "helm chart"],
        "Ansible": [],
        "Nginx": [],
        "Monitoring": ["observability", "prometheus", "grafana", "datadog"],
    },
    "web": {
        "React": ["react.js", "reactjs"],
        "Next.js": ["nextjs"],
        "Vue": ["vue.js", "vuejs"],
        "Angular": [],
        "Node.js": ["node", "nodejs", "express", "express.js"],
        "HTML": ["html5"],
        "CSS": ["css3", "tailwind", "tailwindcss", "sass", "scss"],
        "REST APIs": ["rest", "restful", "rest api", "restful apis", "api development"],
        "GraphQL": [],
        "FastAPI": [],
        "Flask": [],
        "Django": [],
        ".NET": ["dotnet", "asp.net", ".net core", "asp.net core"],
        "Spring": ["spring boot"],
        "Gradio": [],
        "Streamlit": [],
        "Svelte": ["sveltekit"],
        "Redux": [],
        "Laravel": [],
        "Ruby on Rails": ["ruby on rails"],
        "gRPC": [],
        "WebSockets": ["websocket", "web sockets"],
        "UI/UX": ["ui design", "ux design", "ui/ux design", "user experience design"],
        "Figma": [],
    },
    "mobile": {
        "Android": ["android development", "android studio"],
        "iOS": ["ios development", "swiftui"],
        "React Native": [],
        "Flutter": [],
    },
    "practice": {
        "Git": ["github", "gitlab", "version control"],
        "Agile": ["scrum", "kanban", "sprints"],
        "Testing": ["unit testing", "unit tests", "pytest", "jest", "test automation", "tdd"],
        "System Design": ["distributed systems", "scalability", "microservices"],
        "Data Structures & Algorithms": ["data structures", "algorithms", "dsa"],
        "OOP": ["object oriented programming", "object-oriented programming", "object-oriented"],
        "Security": ["cybersecurity", "authentication", "oauth"],
        "Code Review": ["code reviews", "reviewing code"],
        "Debugging": ["troubleshooting"],
        "Technical Writing": ["technical documentation", "writing documentation"],
        "Accessibility": ["a11y", "wcag"],
        "Design Patterns": [],
        "Performance Optimization": ["performance optimisation", "performance tuning", "profiling"],
    },
    "soft": {
        "Communication": ["communication skills", "stakeholder communication", "presenting"],
        "Teamwork": ["collaboration", "cross-functional", "team player"],
        "Leadership": ["mentoring", "mentorship", "led a team", "team lead"],
        "Problem Solving": ["problem-solving", "analytical thinking", "critical thinking"],
        "Time Management": ["prioritization", "prioritisation", "managing deadlines"],
        "Adaptability": ["adaptable", "fast learner", "quick learner"],
        "Attention to Detail": ["detail-oriented", "detail oriented"],
    },
}

CATEGORY_LABELS = {
    "language": "Programming language",
    "ml": "ML / AI concept",
    "ml_tool": "ML / AI tooling",
    "data": "Data",
    "database": "Database",
    "cloud": "Cloud / DevOps",
    "web": "Web / API",
    "mobile": "Mobile",
    "practice": "Engineering practice",
    "soft": "Soft skill",
}

# too ambiguous on their own (cv = resume, rest = "rest assured", etc)
_AMBIGUOUS = {"ts", "tf", "dl", "cv", "rl", "ml", "node", "express", "rest", "mongo",
              "lambda", "s3", "containers", "transformers", "sprints", "presenting",
              "go", "excel", "spring",  # "go to", "excel at", "spring internship"
              "helm", "hive", "profiling"}  # "at the helm", "customer profiling"

# C and R are single letters so only match them inside a list of languages
_SINGLE_LETTER_CONTEXT = {
    "C": r"(?<![a-z0-9+#./-])c(?=\s*(?:/|,)\s*(?:c\+\+|c#|(?:python|java|rust|go)\b))",
    "R":r"(?:(?<=python,\s)|(?<=python\s/\s)|(?<=python/)|(?<=sql,\s))r(?![a-z0-9+#])",
}


@dataclass(frozen=True)
class Skill:
    name: str
    category: str

    @property
    def category_label(self) -> str:
        return CATEGORY_LABELS.get(self.category, self.category)


def _alias_pattern(alias: str) -> str:
    escaped = re.escape(alias.lower())
    # "fine tuning" should also match "fine-tuning" / "finetuning"
    escaped = escaped.replace(r"\ ", r"[\s-]+").replace(r"\-", r"[\s-]?")
    # \b doesn't work with c++ / c# / .net so use custom boundaries
    return rf"(?<![a-z0-9+#]){escaped}(?![a-z0-9+#]|\.[a-z])"


@lru_cache(maxsize=1)
def _compiled() -> list[tuple[Skill, re.Pattern[str]]]:
    compiled: list[tuple[Skill, re.Pattern[str]]] = []
    for category, skills in TAXONOMY.items():
        for name, aliases in skills.items():
            skill = Skill(name, category)
            if name in _SINGLE_LETTER_CONTEXT:
                patterns = [_SINGLE_LETTER_CONTEXT[name]]
                patterns += [_alias_pattern(a) for a in aliases]
            else:
                terms = {name.lower(), *(a.lower() for a in aliases)}
                terms -= _AMBIGUOUS
                patterns = [_alias_pattern(t) for t in sorted(terms, key=len, reverse=True)]
            compiled.append((skill, re.compile("|".join(patterns), re.IGNORECASE)))
    return compiled


def extract_skills(text: str) -> set[Skill]:
    lowered = text.lower()
    return {skill for skill, pattern in _compiled() if pattern.search(lowered)}


# if you've used the thing on the left you've done the thing on the right
IMPLIES = {
    "FastAPI": ["REST APIs"],
    "Flask": ["REST APIs"],
    "Django": ["REST APIs"],
    "Node.js": ["REST APIs"],
    "Spring": ["REST APIs", "Java"],
    "PyTorch": ["Deep Learning"],
    "TensorFlow": ["Deep Learning"],
    "Keras": ["Deep Learning"],
    "scikit-learn": ["Machine Learning"],
    "XGBoost": ["Machine Learning"],
    "Fine-tuning": ["Machine Learning"],
    "LangChain": ["LLMs"],
    "LlamaIndex": ["LLMs"],
    "OpenAI API": ["LLMs"],
    "Kubernetes": ["Docker"],
    "Helm": ["Kubernetes"],
    "Next.js": ["React"],
    "React Native": ["React"],
    "Redux": ["React"],
    "Flutter": ["Dart"],
    "Laravel": ["PHP"],
    "Ruby on Rails": ["Ruby"],
    "Databricks": ["Spark"],
    "AI Agents": ["LLMs"],
    "Anthropic API": ["LLMs"],
    "vLLM": ["LLMs"],
}


def with_implied(skills: set[Skill]) -> set[Skill]:
    by_name = {s.name: s for s in all_skills()}
    out = set(skills)
    # follow chains too: Helm -> Kubernetes -> Docker
    todo = list(skills)
    while todo:
        for name in IMPLIES.get(todo.pop().name, []):
            if by_name[name] not in out:
                out.add(by_name[name])
                todo.append(by_name[name])
    return out


def all_skills() -> list[Skill]:
    return [skill for skill, _ in _compiled()]
