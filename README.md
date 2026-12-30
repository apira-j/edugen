# EduGen

Real courses in the right order, for people who want to work in AI.

Choose a career, such as AI engineer, or paste a job ad. EduGen compares it with what you know and builds a path from 602 real courses. A daily streak and a tree that grows help you keep going.

Demo: https://edugen-9fx7.onrender.com

EduGen began as a project at ECE Paris (P15). This repository is a new version, written from scratch.

## What it does

- **Learning path:** 40 skills are linked by their prerequisites. The app finds what is missing before your goal, sorts it, and picks one course per skill.
- **Job match:** finds skills in an English or French job ad, shows your match and the courses that close the gap.
- **Recommendations:** ranked by your goal, interests, own words, prerequisites and course rating.
- **Skill map:** what you have, what you can start now, and what comes later.
- **Streak and tree:** each day of learning counts. Finished courses become fruits. After a break the leaves turn orange, but the tree never shrinks.

## How the matching works

Each course becomes a TF-IDF vector. TruncatedSVD groups related words into 100 topics. The two similarities are averaged.

33 test sentences, 602 courses. A course is right if it teaches the expected skill.

| Mode | Top 1 | hit@5 | MRR@5 |
|---|---|---|---|
| tfidf | 0.48 | 0.73 | 0.57 |
| svd | 0.48 | 0.64 | 0.54 |
| hybrid | 0.52 | 0.70 | 0.58 |

The hybrid is slightly better for the first result and slightly worse for the top 5, so there is no clear winner. Both fail when a sentence uses other words than the course, such as "learn to code with no experience". Sentence embeddings are the next thing to test. The sentences were written with AI help. Run it with `python -m eval.run` in `backend`.

## Data

- 590 courses come from [Coursera Courses Dataset 2021](https://www.kaggle.com/datasets/khusheekapoor/coursera-courses-dataset-2021) on Kaggle. The importer reads 3,522 rows and keeps those whose title clearly names one of the skills, removes duplicates and shortens the descriptions.
- The dataset is from 2021, so newer courses on language models, MLOps and other gaps were added by hand in `backend/data/extra_courses.json`.
- Ratings are from 2021. Some pages may have moved: `python -m tools.check_links` finds them.
- The first course of most skills was chosen by hand.

To import again, put `Coursera.csv` in `backend/data/raw/` and run `python -m tools.import_kaggle` in `backend`.

## Run it

You need Python 3.13 and Node 22.

```bash
cd frontend
npm install
npm run build
cd ../backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.api:app
```

Open http://localhost:8000. While changing the frontend, also run `npm run dev` in `frontend` and open the address it shows.

Tests: `pytest` in `backend` (74 tests), `npm test` in `frontend` (10 tests).

## Limits

- There is no login. The profile belongs to one browser. The browser keeps a copy, so the streak survives when free hosting erases the database.
- Opening a course counts as a day of learning. The app cannot know if you really studied.
- Job match looks for a list of words. It does not understand "no Python needed".

## Project structure

| File | Job |
|---|---|
| `backend/app/graph.py` | Prerequisites, learning path, skills in a job ad |
| `backend/app/recommender.py` | TF-IDF, SVD and ranking |
| `backend/app/db.py` | SQLite tables and profiles |
| `backend/app/api.py` | FastAPI routes |
| `backend/data/` | Courses, skills, careers |
| `backend/tools/` | Kaggle import and link check |
| `backend/eval/` | Test sentences and measurement |
| `frontend/src/` | React and Tailwind pages |

## Put it online

In Render choose **New > Blueprint** and pick this repository. No key is needed.
