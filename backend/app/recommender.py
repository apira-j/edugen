"""Finds the courses that fit a person: text similarity plus how ready they are to start."""

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

TOPICS = 24  # number of topics kept by the SVD
MODES = ("tfidf", "svd", "hybrid")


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
        skills = [self.graph.skills[skill] for skill in course["teaches"]]
        areas = [self.graph.areas[skill["area"]]["name"] for skill in skills]
        names = [skill["name"] for skill in skills]
        # The title and the skill names say more than the description, so they count twice.
        return " ".join([course["title"]] * 2 + names * 2 + areas + [course["description"]])

    def similarity(self, query, mode="hybrid", weight=0.5):
        """One score per course. weight is the share of the SVD score in the hybrid mode."""
        vector = self.vectorizer.transform([query])
        words = (self.tfidf @ vector.T).toarray().ravel()
        projected = self.svd.transform(vector)
        length = np.linalg.norm(projected)
        topics = self.topics @ (projected / length).ravel() if length else np.zeros(len(self.courses))
        topics = np.clip(topics, 0, 1)
        return {"tfidf": words, "svd": topics, "hybrid": (1 - weight) * words + weight * topics}[mode]

    def search(self, query, limit=10, mode="hybrid"):
        scores = self.similarity(query, mode)
        order = np.argsort(-scores, kind="stable")[:limit]
        return [self.courses[index] for index in order if scores[index] > 0]

    def recommend(self, interests, text, known, completed, limit=9):
        """Rank the courses that teach something new, in the chosen areas or close to the free text."""
        similarity = self.similarity(text) if text else np.zeros(len(self.courses))
        results = []
        for course, score in zip(self.courses, similarity):
            new_skills = [skill for skill in course["teaches"] if skill not in known]
            if not new_skills or course["id"] in completed:
                continue
            areas = {self.graph.skills[skill]["area"] for skill in course["teaches"]}
            in_area = bool(areas & set(interests))
            if not in_area and score < 0.15:
                continue
            needed = self.graph.direct_requirements(course["teaches"])
            missing = [skill for skill in needed if skill not in known]
            ready = 1 - len(missing) / len(needed) if needed else 1.0
            level = 1 - (course["level"] - 1) / 2  # easier first when everything else is equal
            total = 0.45 * score + 0.25 * in_area + 0.25 * ready + 0.05 * level
            results.append(
                {**course, "score": round(float(total), 3), "missing": missing, "matches_text": bool(score >= 0.15)}
            )
        return sorted(results, key=lambda item: (-item["score"], item["title"]))[:limit]
