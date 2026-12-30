import pytest
from fastapi.testclient import TestClient

from app import api
from app.graph import SkillGraph


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("EDUGEN_DB", str(tmp_path / "test.db"))
    with TestClient(api.app) as client:
        yield client


def new_profile(client, **data):
    response = client.post("/api/profiles", json={"interests": ["data"], **data})
    assert response.status_code == 201
    return response.json()


def test_every_skill_can_be_learned_from_zero(client):
    profile = new_profile(client)
    for skill in api.GRAPH.skills:
        path = client.get(f"/api/profiles/{profile['id']}/path", params={"goal": skill}).json()
        known = set()
        for step in path["steps"]:
            assert set(api.GRAPH.direct_requirements(step["teaches"])) <= known, (skill, step["title"])
            known |= set(step["teaches"])
        assert skill in known


@pytest.mark.parametrize("area", list(api.GRAPH.areas))
def test_default_path_follows_the_main_interest(client, area):
    """The old version showed 'Data and machine learning' to everyone."""
    profile = new_profile(client, interests=[area])
    assert client.get(f"/api/profiles/{profile['id']}/path").json()["goal"] == api.GRAPH.areas[area]["goal"]


def test_chosen_goal_comes_before_the_main_interest(client):
    profile = new_profile(client, goal="react")
    assert client.get(f"/api/profiles/{profile['id']}/path").json()["goal"] == "react"


def test_known_skills_shorten_the_path(client):
    def hours(known):
        profile = new_profile(client, known=known)
        return client.get(f"/api/profiles/{profile['id']}/path").json()["hours"]

    assert hours(["python", "pandas"]) < hours([])
    assert hours(["machine-learning"]) == 0


def test_recommendations_stay_in_the_chosen_areas(client):
    profile = new_profile(client, interests=["design"])
    for course in client.get(f"/api/profiles/{profile['id']}/recommendations").json():
        assert any(api.GRAPH.skills[skill]["area"] == "design" for skill in course["teaches"])


def test_free_text_changes_the_list(client):
    def titles(about):
        profile = new_profile(client, about=about)
        return [course["title"] for course in client.get(f"/api/profiles/{profile['id']}/recommendations").json()]

    assert "Recommendation Systems" not in titles("")
    assert "Recommendation Systems" in titles("suggest films and products to people")


def test_completed_course_adds_skills_and_leaves_the_list(client):
    profile = new_profile(client)
    url = f"/api/profiles/{profile['id']}"
    assert "python" in client.put(f"{url}/completed/python-from-zero").json()["skills"]
    recommended = client.get(f"{url}/recommendations").json()
    assert all(course["teaches"] != ["python"] for course in recommended)
    assert "python" not in client.delete(f"{url}/completed/python-from-zero").json()["skills"]


def test_profile_can_be_changed_and_keeps_completed_courses(client):
    profile = new_profile(client)
    url = f"/api/profiles/{profile['id']}"
    client.put(f"{url}/completed/python-from-zero")
    changed = client.put(url, json={"interests": ["web"], "known": ["git"]}).json()
    assert changed["interests"] == ["web"] and changed["completed"] == ["python-from-zero"]


def test_search(client):
    titles = [course["title"] for course in client.get("/api/courses", params={"search": "docker container"}).json()]
    assert titles[0] == "Docker in Practice"
    assert client.get("/api/courses", params={"search": "zzzz"}).json() == []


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
    profile = new_profile(client)
    assert client.put(f"/api/profiles/{profile['id']}/completed/nothing").status_code == 404
    assert client.get(f"/api/profiles/{profile['id']}/path", params={"goal": "magic"}).status_code == 404


def test_a_loop_in_the_prerequisites_is_found():
    skills = [{"id": "a", "requires": ["b"]}, {"id": "b", "requires": ["a"]}]
    with pytest.raises(ValueError, match="Loop"):
        SkillGraph([], skills)
