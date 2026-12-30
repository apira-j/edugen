"""The skill graph: which skills must come before others, and the order in which to learn them."""


class SkillGraph:
    def __init__(self, areas, skills):
        self.areas = {area["id"]: area for area in areas}
        self.skills = {skill["id"]: skill for skill in skills}
        self.depth = {}
        for skill in self.skills:
            self._measure(skill, ())

    def _measure(self, skill, parents):
        """Depth 0 needs nothing. Stops with an error if a skill needs itself, even indirectly."""
        if skill in parents:
            raise ValueError("Loop in the prerequisites: " + " -> ".join([*parents, skill]))
        if skill not in self.depth:
            below = [self._measure(item, (*parents, skill)) for item in self.skills[skill]["requires"]]
            self.depth[skill] = max(below, default=-1) + 1
        return self.depth[skill]

    def direct_requirements(self, skills):
        return sorted({item for skill in skills for item in self.skills[skill]["requires"]} - set(skills))

    def to_learn(self, goal, known):
        """Everything missing before the goal, prerequisites first. A known skill hides what is below it."""
        missing, stack = set(), [goal]
        while stack:
            skill = stack.pop()
            if skill not in known and skill not in missing:
                missing.add(skill)
                stack.extend(self.skills[skill]["requires"])
        return sorted(missing, key=lambda skill: (self.depth[skill], skill))

    def path(self, goal, known, completed, courses):
        """One course per missing skill. A course that teaches two of them is used once."""
        steps, covered = [], set(known)
        order = self.to_learn(goal, known)
        for skill in order:
            if skill in covered:
                continue
            options = [course for course in courses if skill in course["teaches"] and course["id"] not in completed]
            options = [
                course
                for course in options
                if set(self.direct_requirements(course["teaches"])) <= covered  # never ask for something unseen
            ]
            if not options:
                continue
            best = min(options, key=lambda c: (-len(set(c["teaches"]) & set(order)), c["level"], c["hours"]))
            steps.append({**best, "for_skill": skill})
            covered |= set(best["teaches"])
        return {"goal": goal, "steps": steps, "hours": sum(step["hours"] for step in steps)}
