"""
The skill dictionary: which skills we look for and how to find them in text.

Each skill has a category and one or more regular expressions (regex).
\\b means "word boundary", so r"\\bjava\\b" matches "Java" but not "JavaScript".
All patterns are case-insensitive unless the skill is listed in CASE_SENSITIVE.

Swedish compound words: many patterns have no \\b at the END, so that
"Pythonutvecklare" or "Azuremiljö" still count. Short or ambiguous words
keep the end boundary, e.g. "scala" would otherwise match "scalable".

To track a new skill, just add a line here.
"""

SKILLS = {
    # Programming languages
    "Python":       ("Language", [r"\bpython", r"\bpyspark\b"]),
    "SQL":          ("Language", [r"\bsql\b", r"\bt-sql\b", r"\btsql\b"]),
    "Java":         ("Language", [r"\bjava\b"]),
    "JavaScript":   ("Language", [r"\bjavascript\b", r"\btypescript\b"]),
    "C#":           ("Language", [r"\bc#", r"(?<!\w)\.net\b"]),
    "C++":          ("Language", [r"\bc\+\+"]),
    "Scala":        ("Language", [r"\bscala\b"]),
    "SAS":          ("Language", [r"\bSAS\b"]),

    # Cloud platforms
    "Azure":        ("Cloud", [r"\bazure"]),
    "AWS":          ("Cloud", [r"\baws\b", r"amazon web services"]),
    "GCP":          ("Cloud", [r"\bgcp\b", r"google cloud", r"\bbigquery\b"]),

    # Data platforms and tools
    "Databricks":   ("Data platform", [r"\bdatabricks"]),
    "Snowflake":    ("Data platform", [r"\bsnowflake"]),
    "Microsoft Fabric": ("Data platform", [r"\bfabric\b"]),
    "Azure Data Factory": ("Data platform", [r"data factory", r"\badf\b"]),
    "Synapse":      ("Data platform", [r"\bsynapse"]),
    "Spark":        ("Data platform", [r"\bspark\b", r"\bpyspark\b"]),
    "Kafka":        ("Data platform", [r"\bkafka"]),
    "Airflow":      ("Data platform", [r"\bairflow"]),
    "dbt":          ("Data platform", [r"\bdbt\b"]),
    "SSIS":         ("Data platform", [r"\bssis\b"]),

    # Databases
    "SQL Server":   ("Database", [r"sql server", r"\bmssql\b"]),
    "PostgreSQL":   ("Database", [r"\bpostgres(ql)?"]),
    "Oracle":       ("Database", [r"\boracle"]),
    "MongoDB":      ("Database", [r"\bmongo(db)?"]),

    # BI and visualisation
    "Power BI":     ("BI", [r"power\s?bi"]),
    "Tableau":      ("BI", [r"\btableau"]),
    "Qlik":         ("BI", [r"\bqlik"]),
    "Excel":        ("BI", [r"\bexcel\b"]),

    # DevOps and engineering practices
    "Git":          ("DevOps", [r"\bgit\b", r"\bgithub\b", r"\bgitlab\b"]),
    "Docker":       ("DevOps", [r"\bdocker"]),
    "Kubernetes":   ("DevOps", [r"\bkubernetes", r"\bk8s\b"]),
    "Terraform":    ("DevOps", [r"\bterraform"]),
    "CI/CD":        ("DevOps", [r"\bci/cd\b", r"\bcicd\b"]),
    "Linux":        ("DevOps", [r"\blinux"]),

    # Concepts
    "ETL/ELT":      ("Concept", [r"\betl\b", r"\belt\b"]),
    "Data modelling": ("Concept", [r"datamodell", r"data model", r"\bdimensional\b", r"\bkimball\b"]),
    "Machine learning": ("Concept", [r"machine learning", r"maskininlärning", r"\bml\b"]),
    "AI":           ("Concept", [r"\bAI\b", r"\bgenai\b", r"\bllm"]),
}

# Skills whose patterns must match the exact case (e.g. "AI", not "ai" inside words)
CASE_SENSITIVE = {"SAS", "AI"}
