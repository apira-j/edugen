"""Turn the Kaggle file into data/courses.json. Run from backend: python -m tools.import_kaggle

Put Coursera.csv in data/raw first (see the README for the source). A course is kept when its
TITLE clearly names one of our skills. Titles are more reliable than the noisy "Skills" column.
"""

import csv
import html
import json
import re
from pathlib import Path

DATA = Path(__file__).parent.parent / "data"
EXCERPT = 180  # the page shows a short extract and links to the full text on Coursera
PROJECTS = "Coursera Project Network"  # short guided projects, not full courses

# Titles with these words use our skill words in another meaning.
OTHER_FIELDS = re.compile(
    r"dna|genom|epigen|biolog|neuro(?!n|l)|medic|health|clinical|biohack|english|scenic|volunteer|trading|finance|"
    r"homeland|surface|accounting|bioinf|quantum|mechanics|embedded|game|unity|\bios\b|android|swift|teach|"
    r"music|social science|composite|biostat|epidem|chemi|manufactur|part consol|weight reduc|industrial app|"
    r"thermodynam|portfolio construction|waves|\bgo\b|palo alto|apigee|\bsas\b|miro\b|excel\b|spreadsheet|google forms|wordpress|r programming|\bin r\b|with r\b",
    re.I,
)
RULES = {
    "python": r"^(?!.*(data|machine|visuali|analy|statist|deep|tensor|django|flask|text|science|plot|learning|\bgit\b|api|"
    r"\bsql\b|nlp|language proc|image|vision|scrap|cluster|regression|selenium|test)).*python",
    "oop": r"object[- ]oriented|design patterns",
    "algorithms": r"^(?!.*(machine learning|packet|optimization)).*(algorithm|data structures)",
    "git": r"\bgit\b|github|version control",
    "testing": r"software testing|unit test|test automation|automated test|box testing|selenium",
    "linux": r"linux|\bbash\b|\bunix\b|command line",
    "sql": r"\bsql\b(?!.*(spark|injection))",
    "statistics": r"\bstatistic|probability|hypothesis test|bayesian|a/b test",
    "linear-algebra": r"linear algebra|matrix (algebra|methods)",
    "pandas": r"pandas|data (analysis|processing) (with|using) python|data science (in|with) python|python for data|"
    r"python data (analysis|representations)",
    "visualisation": r"data visuali|visuali[sz]ation with|information visuali|tableau|dashboard|matplotlib|seaborn|plotly",
    "databases": r"relational database|databases? (management|design|systems|foundations|engineering)|mongodb|nosql|postgres|mysql",
    "data-engineering": r"data engineer|\bspark\b|hadoop|\betl\b|data pipeline|data warehous|big data",
    "machine-learning": r"^(?!.*(math|algebra|production|deploy|pipeline|reinforcement|project planning|business)).*"
    r"(machine learning|scikit|supervised|predictive model|xgboost)",
    "deep-learning": r"deep learning|neural network|tensorflow|pytorch|keras",
    "nlp": r"natural language proc|\bnlp\b|sentiment|text mining|text classification|sequence models|\bbert\b|word2vec",
    "computer-vision": r"computer vision|image classif|object detection|convolutional|image (recogn|segment|process|underst)|"
    r"face (detect|recogn)|opencv",
    "recommenders": r"recommend(er|ation) system",
    "reinforcement-learning": r"reinforcement learning",
    "mlops": r"mlops|production machine learning|(machine learning|\bml\b|model).*(deploy|pipelines)|"
    r"deploy.*(machine learning|\bml\b|models)",
    "html-css": r"\bhtml5?\b|\bcss3?\b|bootstrap",
    "javascript": r"javascript|jquery|angular",
    "react": r"\breact\b(?! native)",
    "rest-api": r"\brest\b.*\bapi|\bapis?\b|flask|fastapi|django",
    "full-stack": r"full[- ]stack|web application(s)? (dev|in|tech)|building web app",
    "networking": r"computer network|tcp/ip|cloud networking|networking in|network protocols",
    "docker": r"docker|containeri",
    "cloud-basics": r"cloud (computing|concepts|platform fund|infrastructure|practitioner)|aws (fundamentals|cloud)|"
    r"(core|introduction to|fundamentals).*(aws|azure|google cloud)|azure (fundamentals|essentials)",
    "ci-cd": r"devops|continuous (integration|delivery)|jenkins|terraform",
    "kubernetes": r"kubernetes",
    "security-basics": r"cyber ?security|information security|\bit security",
    "web-security": r"application security|secure coding|software security|vulnerabilit|owasp|web security",
    "cryptography": r"cryptograph|encryption",
    "pen-testing": r"penetration test|ethical hack|hacking and patching|threat hunting",
    "user-research": r"user research|usability|ux research|human-centered design",
    "ui-design": r"interface design|\bux design|\bui\b|user experience|visual design|graphic design",
    "prototyping": r"prototyp|figma|adobe xd|wirefram",
    "product": r"product management|agile|scrum|product owner",
}
# The first course of each skill in a learning path, chosen by hand. The others are ranked by the app.
STARTERS = set(
    """python algorithmic-toolbox introduction-git-github unix sql-for-data-science introductiontoprobability
    linear-algebra-machine-learning data-analysis-with-python database-management data-engineering-zoomcamp machine-learning
    neural-networks-deep-learning classification-vector-spaces-in-nlp convolutional-neural-networks generative-ai-with-llms
    llm-zoomcamp fundamentals-of-reinforcement-learning mlops-zoomcamp html-css-javascript-for-web-developers javascript
    front-end-react fastapi-tutorial full-stack-open computer-networking docker-get-started introduction-to-cloud
    uva-darden-continous-delivery-devops""".split()
)

LEVELS = {"Beginner": 1, "Conversant": 2, "Intermediate": 2, "Advanced": 3}
EASY = re.compile(
    r"introduct|beginner|basics|getting started|fundamental|foundations|essentials|crash course|first ", re.I
)


def clean(text):
    text = html.unescape(text)
    text = re.sub(r"(?<=\w)\ufffd(?=(ll|re|ve|s|t|m|d)\b)", "'", text)  # the file has lost its apostrophes
    text = re.sub(r"[^\x20-\x7e\u00a0-\u024f\u2010-\u2027]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def excerpt(text):
    text = clean(text)
    return text if len(text) <= EXCERPT else text[:EXCERPT].rsplit(" ", 1)[0].rstrip(".,;:") + "…"


def convert(row):
    title = clean(row["Course Name"])
    teaches = (
        [] if OTHER_FIELDS.search(title) else [skill for skill, rule in RULES.items() if re.search(rule, title, re.I)]
    )
    if not teaches or not re.fullmatch(r"https://www\.coursera\.org/learn/[\w-]+", row["Course URL"].strip()):
        return None
    # The file calls some introductions "Advanced". There, the title is trusted.
    level = 1 if EASY.search(title) else LEVELS.get(row["Difficulty Level"], 2)
    try:
        rating = float(row["Course Rating"])
    except ValueError:
        rating = None  # "Not Calibrated"
    return {
        "title": title,
        "provider": clean(row["University"]),
        "level": level,
        "rating": rating,
        "url": row["Course URL"].strip(),
        "teaches": teaches,
        "description": excerpt(row["Course Description"]),
        "project": row["University"].strip() == PROJECTS,
        "source": "Kaggle",
    }


def main():
    with (DATA / "raw" / "Coursera.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    extra = json.loads((DATA / "extra_courses.json").read_text(encoding="utf-8"))
    dead_file = DATA / "dead_links.json"  # written by tools/check_links.py
    dead = set(json.loads(dead_file.read_text(encoding="utf-8"))) if dead_file.exists() else set()
    courses, titles = {}, set()
    for course in [*extra, *filter(None, map(convert, rows))]:
        key = (course["title"].lower(), course["provider"])
        if key not in titles and course["url"] not in dead:  # the same course is listed once per specialization
            titles.add(key)
            slug = course.get("id") or course["url"].rsplit("/", 1)[-1].lower()
            courses.setdefault(slug, {**course, "id": slug, "start": slug in STARTERS})
    missing = STARTERS - set(courses)
    if missing:
        raise SystemExit(f"Starter courses not found: {sorted(missing)}")
    text = json.dumps(list(courses.values()), indent=1, ensure_ascii=False)
    (DATA / "courses.json").write_text(text + "\n", encoding="utf-8")
    print(f"{len(rows)} rows read, {len(courses)} courses kept")


if __name__ == "__main__":
    main()
