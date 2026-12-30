# EduGen

Course recommendations and a learning path that starts from what you already know.

Choose the areas you like and the skills you have. EduGen suggests courses, orders them so that each one prepares the next, and shows your progress on a skill map.

EduGen began as a project at ECE Paris (P15). This repository is a new version, written from scratch. The course catalogue is made up for the demo.

## How it works

- **Matching:** each course becomes a TF-IDF vector. TruncatedSVD groups related words into 24 topics. The two similarities are averaged.
- **Ranking:** the match with what you wrote, your areas, whether you have the prerequisites, and the level.
- **Learning path:** 39 skills are linked by their prerequisites. The app finds what is missing before your goal, sorts it, and picks one course per skill.

## Results

32 test sentences, 59 courses. A course is right if it teaches the expected skill.

| Mode | Top 1 | hit@5 | MRR@5 |
|---|---|---|---|
| TF-IDF | 0.91 | 1.00 | 0.95 |
| SVD | 0.88 | 1.00 | 0.92 |
| Hybrid | 0.91 | 1.00 | 0.94 |

The hybrid does not beat plain TF-IDF here. The catalogue is small, and the test sentences, written with AI help, share many words with the courses. Run it with `python -m eval.run` in `backend`.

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

Tests: `pytest` in `backend` (20 tests), `npm test` in `frontend` (4 tests).

## Limits

- There is no login. The browser remembers a random profile id.
- On Render's free plan the SQLite file is erased at each restart, so profiles are lost.
- The app learns nothing from other users: there is no real usage data.

## Project structure

| File | Job |
|---|---|
| `backend/app/recommender.py` | TF-IDF, SVD and ranking |
| `backend/app/graph.py` | Prerequisites and learning path |
| `backend/app/db.py` | SQLite tables and profiles |
| `backend/app/api.py` | FastAPI routes |
| `backend/data/` | Courses, skills and areas |
| `backend/eval/` | Test sentences and measurement |
| `frontend/src/` | React and Tailwind pages |

## Put it online

In Render choose **New > Blueprint** and pick this repository. No key is needed.
