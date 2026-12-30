# EduGen

Real courses in the right order, for people who want to work in AI.

Choose a career, such as AI engineer, or paste a job ad. EduGen compares it with what you know and builds a path from 602 real courses. A daily streak and a tree that grows help you keep going.

Demo: https://edugen-9fx7.onrender.com/?demo (opens with a sample profile, no sign-up)

EduGen began as a project at ECE Paris (P15). This repository is a new version, written from scratch.

## What it does

- **Learning path:** 40 skills are linked by their prerequisites. The app finds what is missing before your goal, sorts it, and picks one course per skill.
- **Job match:** finds skills in an English or French job ad, shows your match and the courses that close the gap.
- **Recommendations:** ranked by your goal, interests, own words, prerequisites and course rating.
- **Skill map:** what you have, what you can start now, and what comes later.
- **Streak and tree:** each day of learning counts. Finished courses become fruits. After a break the leaves turn orange, but the tree never shrinks.

## How the matching works

The search understands meaning, not only words. "Spot cars in photographs" finds courses on image processing and computer vision.

- **Meaning (70%):** an embedding model, [WordLlama](https://github.com/dleemiller/WordLlama), turns each course and each search into 256 numbers. Similar meanings give similar numbers.
- **Words (30%):** TF-IDF still helps with exact names such as Docker or React.

The model has one vector per word piece and averages them. It is weaker than a full transformer, but it needs 16 MB and no PyTorch, so the whole app uses about 220 MB and runs on a free server.

### Results

44 sentences written before the embeddings were tried, and never used to choose a setting. A course is right if it teaches the expected skill.

| Search | Top 1 | hit@5 | MRR@5 |
|---|---|---|---|
| TF-IDF | 0.30 | 0.52 | 0.38 |
| TF-IDF + SVD (first version) | 0.23 | 0.43 | 0.30 |
| Embeddings | 0.43 | 0.70 | 0.53 |
| Embeddings + TF-IDF | 0.48 | 0.70 | 0.56 |

Top 1: a right course comes first. hit@5: a right course is in the first five.

The settings were chosen on 33 other sentences, where the final version reaches 0.73 and 0.85. All sentences and their expected skills were written with AI help. Run it with `python -m eval.run` in `backend`.

### What still fails

Sentences where no single word points to the answer. "Rent servers instead of buying them" does not find cloud courses, and "how ChatGPT works inside" does not find language model courses. The average of the words loses the order and the context. A small transformer is the next thing to test.

## Data

- 590 courses come from [Coursera Courses Dataset 2021](https://www.kaggle.com/datasets/khusheekapoor/coursera-courses-dataset-2021) on Kaggle. The importer reads 3,522 rows and keeps those whose title clearly names one of the skills, removes duplicates and shortens the descriptions.
- The dataset is from 2021, so newer courses on language models, MLOps and other gaps were added by hand in `backend/data/extra_courses.json`.
- Ratings are from 2021. Some pages may have moved: `python -m tools.check_links` finds them.
- The first course of most skills was chosen by hand.

To import again, put `Coursera.csv` in `backend/data/raw/` and run `python -m tools.import_kaggle` in `backend`.

## Run it

You need Python 3.12 or 3.13 (the embedding package does not support 3.14 yet) and Node 22 or newer.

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

Tests: `pytest` in `backend` (77 tests), `npm test` in `frontend` (12 tests).

## Limits

- There is no login. The profile belongs to one browser. The browser keeps a copy, so the streak survives when free hosting erases the database.
- Opening a course counts as a day of learning. The app cannot know if you really studied.
- Search by meaning works in English only. Job match reads English and French.
- Job match looks for a list of words. It does not understand "no Python needed".

## Project structure

| File | Job |
|---|---|
| `backend/app/graph.py` | Prerequisites, learning path, skills in a job ad |
| `backend/app/recommender.py` | Similarity and ranking |
| `backend/app/embeddings.py` | Text to vector |
| `backend/app/db.py` | SQLite tables and profiles |
| `backend/app/api.py` | FastAPI routes |
| `backend/data/` | Courses, skills, careers |
| `backend/tools/` | Kaggle import and link check |
| `backend/eval/` | Test sentences and measurement |
| `frontend/src/` | React and Tailwind pages |

## Put it online

In Render choose **New > Blueprint** and pick this repository. No key is needed.
