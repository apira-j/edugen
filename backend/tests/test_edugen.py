from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app import api
from app.graph import SkillGraph
from tools.import_kaggle import convert


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("EDUGEN_DB", str(tmp_path / "test.db"))
    with TestClient(api.app) as client:
        yield client


def new_profile(client, **data):
    response = client.post("/api/profiles", json={"interests": ["ai"], **data})
    assert response.status_code == 201
    return response.json()


def get(client, profile, page, **params):
    return client.get(f"/api/profiles/{profile['id']}/{page}", params=params).json()


@pytest.mark.parametrize("goal", [*api.GRAPH.skills, *api.GRAPH.careers])
def test_every_goal_can_be_reached_from_zero(client, goal):
    path = get(client, new_profile(client), "path", goal=goal)
    known = set()
    for step in path["steps"]:
        assert set(api.GRAPH.direct_requirements(step["teaches"])) <= known, step["title"]
        known |= set(step["teaches"])
    assert set(path["skills"]) <= known


@pytest.mark.parametrize("area", list(api.GRAPH.areas))
def test_default_path_follows_the_main_interest(client, area):
    """The old version showed the same path to everyone."""
    assert get(client, new_profile(client, interests=[area]), "path")["goal"] == api.GRAPH.areas[area]["goal"]


def test_career_goal_shows_progress(client):
    path = get(client, new_profile(client, goal="ai-engineer", known=["python", "git"]), "path")
    assert path["name"] == "AI engineer" and path["have"] == ["python", "git"]


def test_known_skills_shorten_the_path(client):
    assert len(get(client, new_profile(client, known=["python", "pandas"]), "path")["steps"]) < 5
    assert get(client, new_profile(client, known=["machine-learning"]), "path")["steps"] == []


def test_every_course_has_a_link_and_known_skills():
    for course in api.json.loads((api.db.ROOT / "data" / "courses.json").read_text(encoding="utf-8")):
        assert course["url"].startswith("https://")
        assert course["teaches"] and set(course["teaches"]) <= set(api.GRAPH.skills)
        assert len(course["description"]) <= 200


def test_recommendations_fit_the_interests_and_vary(client):
    courses = get(client, new_profile(client, interests=["design"]), "recommendations")
    assert all(any(api.GRAPH.skills[skill]["area"] == "design" for skill in course["teaches"]) for course in courses)
    assert len({skill for course in courses for skill in course["teaches"]}) >= 3


def test_free_text_changes_the_list(client):
    def titles(about):
        profile = new_profile(client, about=about)
        return [course["title"] for course in get(client, profile, "recommendations")]

    assert any("Recommender" in title for title in titles("recommender systems that suggest products"))
    assert not any("Recommender" in title for title in titles(""))


def test_job_ad_gives_missing_skills_and_a_path(client):
    profile = new_profile(client, known=["python", "git"])
    ad = "AI engineer intern: Python, LangChain, RAG, Docker and FastAPI. Bases de données appréciées."
    result = client.post(f"/api/profiles/{profile['id']}/match", json={"text": ad}).json()
    assert result["have"] == ["python"]
    assert set(result["missing"]) == {"llm-apps", "docker", "rest-api", "databases"}
    assert "LLM Zoomcamp" in [step["title"] for step in result["steps"]]


def test_job_words_are_whole_words():
    assert api.GRAPH.find_skills("We draw digital capital in a storage room") == {}
    assert set(api.GRAPH.find_skills("CI/CD and UI/UX")) == {"ci-cd", "ui-design"}


def test_completed_course_adds_skills_and_leaves_the_list(client):
    profile = new_profile(client)
    url = f"/api/profiles/{profile['id']}"
    assert "python" in client.put(f"{url}/completed/python").json()["skills"]
    assert client.get(f"{url}/completed").json()[0]["title"].startswith("Programming for Everybody")
    assert all(course["id"] != "python" for course in client.get(f"{url}/recommendations").json())
    assert "python" not in client.delete(f"{url}/completed/python").json()["skills"]


def test_days_are_saved_once_and_only_for_today(client):
    url = f"/api/profiles/{new_profile(client)['id']}/days"
    today = datetime.now(timezone.utc).date()
    client.put(f"{url}/{today}")
    assert client.put(f"{url}/{today}").json()["days"] == [today.isoformat()]
    assert client.put(f"{url}/{today - timedelta(days=5)}").status_code == 422
    assert client.put(f"{url}/tomorrow").status_code == 422


def test_a_lost_profile_can_be_sent_back(client):
    profile = new_profile(
        client, completed=["python", "deleted-course"], days=["2026-12-29", "2026-12-28", "2026-12-29"]
    )
    assert profile["completed"] == ["python"]
    assert profile["days"] == ["2026-12-28", "2026-12-29"]


def test_demo_fills_every_page(client):
    today = datetime.now(timezone.utc).date()
    demo = client.post(f"/api/demo/{today}").json()
    assert demo["completed"] == api.DEMO["completed"]  # every course still exists
    assert today.isoformat() in demo["days"]
    path = get(client, demo, "path")
    assert path["name"] == "AI engineer" and path["have"] and path["steps"]
    assert get(client, demo, "recommendations")
    assert client.post(f"/api/demo/{today}").json()["id"] != demo["id"]  # visitors do not share a profile
    assert client.post("/api/demo/2020-01-01").status_code == 422


def test_profile_can_be_changed_and_keeps_progress(client):
    profile = new_profile(client, completed=["python"], days=[date.today().isoformat()])
    changed = client.put(f"/api/profiles/{profile['id']}", json={"interests": ["web"], "known": ["git"]}).json()
    assert changed["interests"] == ["web"] and changed["completed"] == ["python"] and len(changed["days"]) == 1


def test_search_and_filters(client):
    found = client.get("/api/courses", params={"search": "docker container"}).json()
    assert "docker" in found["courses"][0]["teaches"]
    assert client.get("/api/courses", params={"search": "football"}).json()["total"] == 0
    everything = client.get("/api/courses", params={"skill": "deep-learning"}).json()["total"]
    courses_only = client.get("/api/courses", params={"skill": "deep-learning", "projects": False}).json()
    assert 0 < courses_only["total"] < everything


def test_search_understands_other_words(client):
    """These sentences share few or no words with the right courses."""
    for sentence, skill in (("spot cars in photographs", "computer-vision"), ("beginner coding lessons", "python")):
        found = client.get("/api/courses", params={"search": sentence}).json()["courses"][:5]
        assert any(skill in course["teaches"] for course in found), sentence


def test_empty_and_strange_texts_do_not_crash(client):
    for text in ("", "   ", "🌳", "\u0000", "a" * 300):
        assert client.get("/api/courses", params={"search": text}).status_code == 200
        get(client, new_profile(client, about=text), "recommendations")


def test_starts_again_with_the_same_database(tmp_path, monkeypatch):
    monkeypatch.setenv("EDUGEN_DB", str(tmp_path / "test.db"))
    with TestClient(api.app) as client:
        profile = new_profile(client, completed=["python"])
    with TestClient(api.app) as client:
        assert client.get(f"/api/profiles/{profile['id']}").json()["completed"] == ["python"]


@pytest.mark.parametrize(
    "bad",
    [
        {"interests": []},
        {"interests": ["cooking"]},
        {"interests": ["web"], "known": ["magic"]},
        {"interests": ["web"], "goal": "x"},
    ],
)
def test_bad_profiles_are_rejected(client, bad):
    assert client.post("/api/profiles", json=bad).status_code == 422


def test_unknown_ids(client):
    assert client.get("/api/profiles/nobody").status_code == 404
    url = f"/api/profiles/{new_profile(client)['id']}"
    assert client.put(f"{url}/completed/nothing").status_code == 404
    assert client.get(f"{url}/path", params={"goal": "magic"}).status_code == 404


def test_a_loop_in_the_prerequisites_is_found():
    skills = [{"id": "a", "requires": ["b"]}, {"id": "b", "requires": ["a"]}]
    with pytest.raises(ValueError, match="Loop"):
        SkillGraph([], skills)


def kaggle_row(title, **changes):
    return {
        "Course Name": title,
        "University": "Test University",
        "Difficulty Level": "Advanced",
        "Course Rating": "Not Calibrated",
        "Course URL": "https://www.coursera.org/learn/test",
        "Course Description": "word " * 100,
        **changes,
    }


def test_kaggle_import_cleans_a_row():
    course = convert(kaggle_row("Introduction to Deep Learning"))
    assert (course["teaches"], course["level"], course["rating"]) == (["deep-learning"], 1, None)
    assert course["description"].endswith("…")
    assert convert(kaggle_row("Data Analysis with Python"))["teaches"] == ["pandas"]
    fixed = convert(kaggle_row("Deep Learning", **{"Course Description": "Here you\ufffdll learn"}))
    assert fixed["description"] == "Here you'll learn"


def test_kaggle_import_skips_other_subjects_and_bad_links():
    assert convert(kaggle_row("Algorithms for DNA Sequencing")) is None
    assert convert(kaggle_row("Italian Opera")) is None
    assert convert(kaggle_row("Deep Learning", **{"Course URL": "https://bad.example/x"})) is None
