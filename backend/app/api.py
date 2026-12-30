"""The EduGen API. Run from the backend folder: uvicorn app.api:app --reload"""

import json
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from app import db
from app.graph import SkillGraph
from app.recommender import Recommender

GRAPH = SkillGraph(**json.loads((db.ROOT / "data" / "skills.json").read_text(encoding="utf-8")))
DEMO = json.loads((db.ROOT / "data" / "demo.json").read_text(encoding="utf-8"))
PAGES = Path(__file__).parents[2] / "frontend" / "dist"
state = {}


@asynccontextmanager
async def lifespan(app):
    db.start()
    state["courses"] = db.all_courses()
    state["by_id"] = {course["id"]: course for course in state["courses"]}
    state["recommender"] = Recommender(state["courses"], GRAPH)
    yield


app = FastAPI(title="EduGen", lifespan=lifespan)


def only_known(values, allowed, what):
    unknown = set(values) - set(allowed)
    if unknown:
        raise ValueError(f"Unknown {what}: {', '.join(sorted(unknown))}")
    return list(dict.fromkeys(values))  # no duplicates, same order


class ProfileIn(BaseModel):
    interests: list[str] = Field(min_length=1)  # the first one is the main interest
    known: list[str] = []
    goal: str | None = None  # a career or a skill. None means: use the goal of the main interest
    about: str = Field("", max_length=300)

    @field_validator("interests")
    @classmethod
    def check_interests(cls, value):
        return only_known(value, GRAPH.areas, "area")

    @field_validator("known")
    @classmethod
    def check_known(cls, value):
        return only_known(value, GRAPH.skills, "skill")

    @field_validator("goal")
    @classmethod
    def check_goal(cls, value):
        return value if value is None else only_known([value], {**GRAPH.careers, **GRAPH.skills}, "goal")[0]


class NewProfile(ProfileIn):
    """The browser keeps a copy of the profile, and sends it back if the server has lost its database."""

    completed: list[str] = Field([], max_length=1000)
    days: list[date] = Field([], max_length=4000)


class JobAd(BaseModel):
    text: str = Field(min_length=1, max_length=20000)


def load(profile_id):
    """The saved profile, plus the skills won with completed courses."""
    profile = db.get_profile(profile_id)
    if profile is None:
        raise HTTPException(404, "Profile not found.")
    profile["completed"] = [course for course in profile["completed"] if course in state["by_id"]]
    learned = {skill for course in profile["completed"] for skill in state["by_id"][course]["teaches"]}
    return {**profile, "skills": sorted(set(profile["known"]) | learned)}


def check_today(day):
    if abs((day - datetime.now(timezone.utc).date()).days) > 1:
        raise HTTPException(422, "This day is not today.")


def goal_of(profile):
    return profile["goal"] or GRAPH.areas[profile["interests"][0]]["goal"]


def make_path(goals, profile):
    return GRAPH.path(goals, set(profile["skills"]), set(profile["completed"]), state["courses"])


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/catalogue")
def catalogue():
    counts = {skill: sum(skill in course["teaches"] for course in state["courses"]) for skill in GRAPH.skills}
    keys = ("id", "name", "area", "requires")
    skills = [
        {**{key: skill[key] for key in keys}, "depth": GRAPH.depth[skill["id"]], "courses": counts[skill["id"]]}
        for skill in GRAPH.skills.values()
    ]
    careers = list(GRAPH.careers.values())
    return {"areas": list(GRAPH.areas.values()), "skills": skills, "careers": careers, "total": len(state["courses"])}


@app.get("/api/courses")
def courses(
    search: str = Query("", max_length=300),
    skill: str = "",
    projects: bool = True,
    offset: int = Query(0, ge=0),
    limit: int = Query(48, ge=1, le=100),
):
    if search.strip():
        found = state["recommender"].search(search)
    else:
        found = sorted(state["courses"], key=lambda c: (not c["start"], c["project"], -(c["rating"] or 4.6)))
    found = [c for c in found if (not skill or skill in c["teaches"]) and (projects or not c["project"])]
    return {"total": len(found), "courses": found[offset : offset + limit]}


@app.post("/api/profiles", status_code=201)
def create_profile(body: NewProfile):
    data = body.model_dump()
    data["completed"] = [course for course in dict.fromkeys(body.completed) if course in state["by_id"]]
    data["days"] = sorted({day.isoformat() for day in body.days})
    return load(db.save_profile(data))


@app.post("/api/demo/{day}", status_code=201)
def create_demo(day: date):
    """A new profile with made-up progress, so that a visitor sees every page filled. day is the visitor's today."""
    check_today(day)
    days = [day - timedelta(days=ago) for ago in DEMO["days_ago"]]
    return create_profile(NewProfile(**{key: DEMO[key] for key in DEMO if key != "days_ago"}, days=days))


@app.get("/api/profiles/{profile_id}")
def read_profile(profile_id: str):
    return load(profile_id)


@app.put("/api/profiles/{profile_id}")
def update_profile(profile_id: str, body: ProfileIn):
    load(profile_id)
    db.save_profile(body.model_dump(), profile_id)
    return load(profile_id)


@app.get("/api/profiles/{profile_id}/recommendations")
def recommendations(profile_id: str):
    profile = load(profile_id)
    return state["recommender"].recommend(profile, GRAPH.goal(goal_of(profile))[1])


@app.get("/api/profiles/{profile_id}/path")
def path(profile_id: str, goal: str | None = None):
    profile = load(profile_id)
    goal = goal or goal_of(profile)
    if goal not in GRAPH.skills and goal not in GRAPH.careers:
        raise HTTPException(404, "Unknown goal.")
    name, skills = GRAPH.goal(goal)
    have = [skill for skill in skills if skill in profile["skills"]]
    return {"goal": goal, "name": name, "skills": skills, "have": have, "steps": make_path(skills, profile)}


@app.post("/api/profiles/{profile_id}/match")
def match_job(profile_id: str, body: JobAd):
    """Compare a job ad with the profile. The text is not saved."""
    profile = load(profile_id)
    found = GRAPH.find_skills(body.text)
    have = [skill for skill in found if skill in profile["skills"]]
    missing = [skill for skill in found if skill not in profile["skills"]]
    return {"found": found, "have": have, "missing": missing, "steps": make_path(missing, profile)}


@app.put("/api/profiles/{profile_id}/days/{day}")
def add_day(profile_id: str, day: date):
    """Count a day of learning. The day comes from the browser, because the server has another time zone."""
    load(profile_id)
    check_today(day)
    db.add_day(profile_id, day.isoformat())
    return load(profile_id)


def change_completed(profile_id, course_id, done):
    load(profile_id)
    if course_id not in state["by_id"]:
        raise HTTPException(404, "Course not found.")
    db.set_completed(profile_id, course_id, done)
    return load(profile_id)


@app.put("/api/profiles/{profile_id}/completed/{course_id}")
def complete(profile_id: str, course_id: str):
    return change_completed(profile_id, course_id, True)


@app.delete("/api/profiles/{profile_id}/completed/{course_id}")
def undo_complete(profile_id: str, course_id: str):
    return change_completed(profile_id, course_id, False)


@app.get("/api/profiles/{profile_id}/completed")
def completed_courses(profile_id: str):
    return [state["by_id"][course] for course in load(profile_id)["completed"]]


# After "npm run build", the same server also gives the web page.
if PAGES.exists():
    app.mount("/", StaticFiles(directory=PAGES, html=True))
