"""The EduGen API. Run from the backend folder: uvicorn app.api:app --reload"""

import json
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from app import db
from app.graph import SkillGraph
from app.recommender import Recommender

GRAPH = SkillGraph(**json.loads((db.ROOT / "data" / "skills.json").read_text(encoding="utf-8")))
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
    goal: str | None = None  # None means: use the goal of the main interest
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
        return value if value is None else only_known([value], GRAPH.skills, "skill")[0]


def load(profile_id):
    """The saved profile, plus the skills won with completed courses."""
    profile = db.get_profile(profile_id)
    if profile is None:
        raise HTTPException(404, "Profile not found.")
    learned = {skill for course in profile["completed"] for skill in state["by_id"][course]["teaches"]}
    return {**profile, "skills": sorted(set(profile["known"]) | learned)}


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/catalogue")
def catalogue():
    skills = [{**skill, "depth": GRAPH.depth[skill["id"]]} for skill in GRAPH.skills.values()]
    return {"areas": list(GRAPH.areas.values()), "skills": skills}


@app.get("/api/courses")
def courses(search: str = ""):
    return state["recommender"].search(search[:300]) if search.strip() else state["courses"]


@app.post("/api/profiles", status_code=201)
def create_profile(body: ProfileIn):
    return load(db.save_profile(body.model_dump())["id"])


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
    return state["recommender"].recommend(
        profile["interests"], profile["about"], set(profile["skills"]), set(profile["completed"])
    )


@app.get("/api/profiles/{profile_id}/path")
def path(profile_id: str, goal: str | None = None):
    profile = load(profile_id)
    goal = goal or profile["goal"] or GRAPH.areas[profile["interests"][0]]["goal"]
    if goal not in GRAPH.skills:
        raise HTTPException(404, "Unknown skill.")
    return GRAPH.path(goal, set(profile["skills"]), set(profile["completed"]), state["courses"])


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


# After "npm run build", the same server also gives the web page.
if PAGES.exists():
    app.mount("/", StaticFiles(directory=PAGES, html=True))
