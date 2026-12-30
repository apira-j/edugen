"""The skill graph: which skills must come before others, and the order in which to learn them."""

import re

AVERAGE = 4.6  # used when a course has no rating


class SkillGraph:
    def __init__(self, areas, skills, careers=()):
        self.areas = {area["id"]: area for area in areas}
        self.skills = {skill["id"]: skill for skill in skills}
        self.careers = {career["id"]: career for career in careers}
        self.depth = {}
        for skill in self.skills:
            self._measure(skill, ())
        self.patterns = {
            skill["id"]: re.compile(r"(?<![\w])(?:" + "|".join(map(re.escape, skill["words"])) + r")(?![\w])", re.I)
            for skill in skills
            if skill.get("words")
        }

    def _measure(self, skill, parents):
        """Depth 0 needs nothing. Stops with an error if a skill needs itself, even indirectly."""
        if skill in parents:
            raise ValueError("Loop in the prerequisites: " + " -> ".join([*parents, skill]))
        if skill not in self.depth:
            below = [self._measure(item, (*parents, skill)) for item in self.skills[skill]["requires"]]
            self.depth[skill] = max(below, default=-1) + 1
        return self.depth[skill]

    def goal(self, goal_id):
        """A goal is a career, which needs several skills, or one skill."""
        if goal_id in self.careers:
            return self.careers[goal_id]["name"], self.careers[goal_id]["skills"]
        return self.skills[goal_id]["name"], [goal_id]

    def find_skills(self, text):
        """The skills named in a text such as a job ad, with the words that were found."""
        found = {}
        for skill, pattern in self.patterns.items():
            words = list(dict.fromkeys(match.lower() for match in pattern.findall(text)))
            if words:
                found[skill] = words
        return found

    def direct_requirements(self, skills):
        return sorted({item for skill in skills for item in self.skills[skill]["requires"]} - set(skills))

    def to_learn(self, goals, known):
        """Everything missing before the goals, prerequisites first. A known skill hides what is below it."""
        missing, stack = set(), list(goals)
        while stack:
            skill = stack.pop()
            if skill not in known and skill not in missing:
                missing.add(skill)
                stack.extend(self.skills[skill]["requires"])
        order = list(self.skills)
        return sorted(missing, key=lambda skill: (self.depth[skill], order.index(skill)))

    def path(self, goals, known, completed, courses):
        """One course per missing skill. A course that teaches two of them is used once."""
        steps, covered = [], set(known)
        for skill in self.to_learn(goals, known):
            if skill in covered:
                continue
            options = [course for course in courses if skill in course["teaches"] and course["id"] not in completed]
            # Never suggest a course that needs something the person has not seen yet.
            options = [c for c in options if set(self.direct_requirements(c["teaches"])) <= covered]
            if not options:
                continue
            best = min(
                options,
                key=lambda c: (not c["start"], c["project"], c["level"], len(c["teaches"]), -(c["rating"] or AVERAGE)),
            )
            steps.append({**best, "for_skill": skill})
            covered |= set(best["teaches"])
        return steps
