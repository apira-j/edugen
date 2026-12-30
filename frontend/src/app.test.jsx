import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import App from "./App.jsx";
import Course from "./Course.jsx";
import LearningPath from "./LearningPath.jsx";
import ProfileForm from "./ProfileForm.jsx";
import { getGrowth, getStreak } from "./progress.js";
import { place, skillsFor } from "./SkillMap.jsx";
import { keepCopy, loadProfile } from "./storage.js";
import { buildTree } from "./Tree.jsx";

const catalogue = {
  areas: [
    { id: "data", name: "Data", goal: "ml" },
    { id: "web", name: "Web", goal: "react" },
  ],
  careers: [{ id: "ai-engineer", name: "AI engineer", skills: ["ml"] }],
  skills: [
    { id: "ml", name: "Machine learning", area: "data", requires: [], depth: 0 },
    { id: "js", name: "JavaScript", area: "web", requires: [], depth: 0 },
    { id: "react", name: "React", area: "web", requires: ["js"], depth: 1 },
  ],
};
const profile = { id: "p1", interests: ["web"], known: [], goal: null, about: "", skills: [], completed: ["c1"], days: ["2026-12-30"] };

function mockServer(answer) {
  const calls = [];
  vi.stubGlobal("fetch", async (url, options) => {
    calls.push([options.method, url, options.body && JSON.parse(options.body)]);
    const [status, body] = answer(url, options.method);
    return { ok: status < 400, status, json: async () => body };
  });
  return calls;
}

function pathAnswer(url) {
  const goal = new URL(url, "http://x").searchParams.get("goal") ?? "react";
  return [200, { goal, name: goal, skills: [goal], have: [], steps: [] }];
}

beforeEach(() => localStorage.clear());
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("the path starts from the profile, not from a fixed goal", async () => {
  const calls = mockServer(pathAnswer);
  render(<LearningPath catalogue={catalogue} profile={profile} />);
  await screen.findByText("Your path to react");
  expect(calls.map((call) => call[1])).toEqual(["/api/profiles/p1/path"]);
});

test("a goal chosen by hand is sent to the server", async () => {
  const calls = mockServer(pathAnswer);
  render(<LearningPath catalogue={catalogue} profile={profile} />);
  fireEvent.change(await screen.findByLabelText("Goal"), { target: { value: "ai-engineer" } });
  await screen.findByText("Your path to ai-engineer");
  expect(calls.at(-1)[1]).toBe("/api/profiles/p1/path?goal=ai-engineer");
});

test("the form needs an area, then sends no goal by default", () => {
  const onSave = vi.fn(async () => {});
  render(<ProfileForm catalogue={catalogue} profile={null} onSave={onSave} />);
  fireEvent.click(screen.getByRole("button", { name: "Show my courses" }));
  expect(screen.getByText("Choose at least one area.")).toBeTruthy();
  fireEvent.click(screen.getByLabelText("Web"));
  fireEvent.click(screen.getByRole("button", { name: "Show my courses" }));
  expect(onSave).toHaveBeenCalledWith({ interests: ["web"], known: [], goal: null, about: "" });
});

test("a course opens its own page and counts as studying", () => {
  const onOpen = vi.fn();
  const course = { id: "c", title: "Deep Learning", provider: "X", level: 1, rating: 4.5, url: "https://www.coursera.org/learn/c", description: "" };
  render(<Course course={course} onOpen={onOpen} onComplete={() => {}} />);
  const link = screen.getByRole("link", { name: "Deep Learning" });
  expect(link.getAttribute("href")).toBe(course.url);
  fireEvent.click(link);
  expect(onOpen).toHaveBeenCalled();
});

test("the map puts a skill to the right of what it needs", () => {
  const skills = skillsFor("web", catalogue.skills);
  const { positions } = place(skills);
  expect(skills.map((skill) => skill.id)).toEqual(["js", "react"]);
  expect(positions.react.x).toBeGreaterThan(positions.js.x);
});

test("the streak counts days in a row, across a new year", () => {
  const days = ["2026-12-30", "2026-12-31", "2027-01-01"];
  expect(getStreak(days, "2027-01-01")).toMatchObject({ current: 3, longest: 3, doneToday: true });
});

test("the streak survives until the end of the next day", () => {
  const days = ["2026-12-28", "2026-12-29"];
  expect(getStreak(days, "2026-12-30")).toMatchObject({ current: 2, doneToday: false });
  expect(getStreak(days, "2026-12-31")).toMatchObject({ current: 0, longest: 2, away: 2 });
  expect(getStreak([], "2026-12-30")).toMatchObject({ current: 0, longest: 0, away: 0 });
});

test("the streak ignores a change of clock time", () => {
  const days = ["2027-03-27", "2027-03-28", "2027-03-29"];
  expect(getStreak(days, "2027-03-29").current).toBe(3);
});

test("the tree grows with days and courses", () => {
  expect(getGrowth([], []).stage.name).toBe("Seed");
  expect(getGrowth(["2026-12-30"], []).stage.name).toBe("Sprout");
  expect(getGrowth(["2026-12-30", "2026-12-31"], ["a"]).points).toBe(5);
  expect(getGrowth([], Array(30).fill("a")).next).toBeNull();
  const sizes = [1, 5, 15, 35, 70].map((points) => buildTree(points).branches.length);
  expect(sizes).toEqual([...sizes].sort((a, b) => a - b));
  expect(sizes[4]).toBeGreaterThan(sizes[0]);
});

test("a profile lost by the server is sent back with its streak", async () => {
  keepCopy(profile);
  const calls = mockServer((url, method) => (method === "GET" ? [404, {}] : [201, { ...profile, id: "p2" }]));
  expect((await loadProfile()).id).toBe("p2");
  expect(calls[1][2]).toMatchObject({ completed: ["c1"], days: ["2026-12-30"] });
});

function appAnswer(url, method) {
  if (url === "/api/catalogue") return [200, { ...catalogue, total: 3 }];
  if (url.startsWith("/api/demo/")) return [201, { ...profile, id: "demo1" }];
  if (method === "GET" && url === "/api/profiles/p1") return [200, profile];
  if (url.endsWith("/path")) return pathAnswer(url);
  return [200, []];
}

test("the demo opens in one click and can be left", async () => {
  mockServer(appAnswer);
  render(<App />);
  fireEvent.click(await screen.findByRole("button", { name: "Try a demo profile" }));
  await screen.findByText("Your path to react");
  expect(JSON.parse(localStorage.getItem("edugen"))).toMatchObject({ id: "demo1", demo: true });
  fireEvent.click(screen.getByRole("button", { name: "Create my own profile" }));
  await screen.findByText("What do you want to learn?");
  expect(localStorage.getItem("edugen")).toBeNull();
});

test("a demo link never replaces a saved profile", async () => {
  keepCopy(profile);
  history.replaceState(null, "", "/?demo");
  const calls = mockServer(appAnswer);
  render(<App />);
  await screen.findByText("Courses for you");
  expect(calls.some((call) => call[1].startsWith("/api/demo"))).toBe(false);
  history.replaceState(null, "", "/");
});
