"""Finds the courses that fit a person: text similarity, goal, prerequisites and rating."""

from collections import Counter
from functools import cached_property

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer

from app.embeddings import embed
from app.graph import AVERAGE

# words: TF-IDF. svd: the first version of EduGen, kept for the comparison in eval/run.py.
# meaning: embeddings. both: words and meaning together, used by the app.
MODES = ("words", "svd", "meaning", "both")
MEANING = 0.7  # share of the embeddings in "both", chosen on eval/queries.json
CLOSE = 0.15  # similarity from which a course counts as close to a text


def unit(rows):
    """Give every row length 1, so that a product of two rows is their similarity."""
    return rows / np.maximum(np.linalg.norm(rows, axis=-1, keepdims=True), 1e-9)


class Recommender:
    def __init__(self, courses, graph):
        self.courses = courses
        self.graph = graph
        texts = [self._text(course) for course in courses]
        titled = [f"{course['title']} {text}" for course, text in zip(courses, texts)]  # titles count twice
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        self.tfidf = self.vectorizer.fit_transform(titled)
        vectors = embed(texts)
        self.average = vectors.mean(axis=0)  # what all courses share says nothing about one of them
        self.vectors = unit(vectors - self.average)

    def _text(self, course):
        names = ", ".join(self.graph.skills[skill]["name"] for skill in course["teaches"])
        return f"{course['title']}. {names}. {course['description']}"

    @cached_property
    def svd(self):
        svd = TruncatedSVD(n_components=100, random_state=0)
        return svd, unit(svd.fit_transform(self.tfidf))

    def similarity(self, query, mode="both"):
        """One score per course, usually between 0 and 1."""
        words = (self.tfidf @ self.vectorizer.transform([query]).T).toarray().ravel()
        if mode == "words":
            return words
        if mode == "svd":
            svd, topics = self.svd
            return (words + topics @ unit(svd.transform(self.vectorizer.transform([query])))[0]) / 2
        meaning = self.vectors @ unit(embed([query])[0] - self.average) if query.strip() else words
        return meaning if mode == "meaning" else MEANING * meaning + (1 - MEANING) * words

    def search(self, query, limit=None, mode="both", lowest=CLOSE):
        scores = self.similarity(query, mode)
        order = np.argsort(-scores, kind="stable")
        return [self.courses[index] for index in order if scores[index] >= lowest][:limit]

    def recommend(self, profile, goals, limit=12, per_skill=2):
        """Rank the courses that teach something new, with at most per_skill courses for one skill."""
        known, needed = set(profile["skills"]), set(self.graph.to_learn(goals, set(profile["skills"])))
        text = profile["about"]
        similarity = self.similarity(text) if text else np.zeros(len(self.courses))
        results = []
        for course, score in zip(self.courses, similarity):
            if course["id"] in profile["completed"] or set(course["teaches"]) <= known:
                continue
            in_area = any(self.graph.skills[skill]["area"] in profile["interests"] for skill in course["teaches"])
            for_goal = bool(needed & set(course["teaches"]))
            if not in_area and not for_goal and score < CLOSE:
                continue
            requirements = self.graph.direct_requirements(course["teaches"])
            missing = [skill for skill in requirements if skill not in known]
            ready = 1 - len(missing) / len(requirements) if requirements else 1.0
            total = (
                0.35 * score
                + 0.20 * for_goal
                + 0.15 * in_area
                + 0.30 * ready
                + 0.10 * ((course["rating"] or AVERAGE) - 4)  # 4.0 stars gives 0, 5.0 gives 0.10
                + 0.05 * course["start"]
                - 0.05 * course["project"]
                - 0.03 * (course["level"] - 1)
            )
            result = {"score": round(float(total), 3), "missing": missing, "for_goal": for_goal}
            results.append({**course, **result, "matches_text": bool(score >= CLOSE)})

        chosen, count = [], Counter()
        for course in sorted(results, key=lambda item: (-item["score"], item["title"])):
            if all(count[skill] < per_skill for skill in course["teaches"]):
                chosen.append(course)
                count.update(course["teaches"])
        return chosen[:limit]
