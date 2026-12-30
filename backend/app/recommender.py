"""Finds the courses that fit a person: text similarity, goal, prerequisites and rating."""

from collections import Counter

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from app.graph import AVERAGE

TOPICS = 100  # number of topics kept by the SVD
MODES = ("tfidf", "svd", "hybrid")
CLOSE = 0.15  # similarity from which a course counts as close to the free text


class Recommender:
    def __init__(self, courses, graph):
        self.courses = courses
        self.graph = graph
        texts = [self._text(course) for course in courses]
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        self.tfidf = self.vectorizer.fit_transform(texts)
        # SVD groups words that appear together, so a course can match without sharing the exact words.
        self.svd = TruncatedSVD(n_components=TOPICS, random_state=0)
        self.topics = normalize(self.svd.fit_transform(self.tfidf))

    def _text(self, course):
        # The title says more than the description, so it counts twice.
        names = [self.graph.skills[skill]["name"] for skill in course["teaches"]]
        return " ".join([course["title"]] * 2 + names + [course["description"]])

    def similarity(self, query, mode="hybrid", weight=0.5):
        """One score per course. weight is the share of the SVD score in the hybrid mode."""
        vector = self.vectorizer.transform([query])
        words = (self.tfidf @ vector.T).toarray().ravel()
        projected = self.svd.transform(vector)
        length = np.linalg.norm(projected)
        topics = self.topics @ (projected / length).ravel() if length > 1e-9 else np.zeros(len(self.courses))
        topics = np.clip(topics, 0, 1)
        return {"tfidf": words, "svd": topics, "hybrid": (1 - weight) * words + weight * topics}[mode]

    def search(self, query, limit=None, mode="hybrid"):
        scores = self.similarity(query, mode)
        order = np.argsort(-scores, kind="stable")
        return [self.courses[index] for index in order if scores[index] > 0.05][:limit]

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
