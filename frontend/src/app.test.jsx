import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import LearningPath from "./LearningPath.jsx";
import ProfileForm from "./ProfileForm.jsx";
import { place, skillsFor } from "./SkillMap.jsx";

const catalogue = {
  areas: [
    { id: "data", name: "Data", goal: "ml" },
    { id: "web", name: "Web", goal: "react" },
  ],
  skills: [
    { id: "ml", name: "Machine learning", area: "data", requires: [], depth: 0 },
    { id: "js", name: "JavaScript", area: "web", requires: [], depth: 0 },
    { id: "react", name: "React", area: "web", requires: ["js"], depth: 1 },
  ],
};
const profile = { id: "p1", interests: ["web"], known: [], skills: [], completed: [] };

function mockServer() {
  const urls = [];
  vi.stubGlobal("fetch", async (url) => {
    urls.push(url);
    const goal = new URL(url, "http://x").searchParams.get("goal") ?? "react";
    return { ok: true, json: async () => ({ goal, steps: [], hours: 0 }) };
  });
  return urls;
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("the path starts from the profile, not from a fixed goal", async () => {
  const urls = mockServer();
  render(<LearningPath catalogue={catalogue} profile={profile} />);
  await screen.findByText("Your path to React");
  expect(urls).toEqual(["/api/profiles/p1/path"]);
});

test("a goal chosen by hand is sent to the server", async () => {
  const urls = mockServer();
  render(<LearningPath catalogue={catalogue} profile={profile} />);
  fireEvent.change(await screen.findByLabelText("Goal"), { target: { value: "ml" } });
  await screen.findByText("Your path to Machine learning");
  expect(urls.at(-1)).toBe("/api/profiles/p1/path?goal=ml");
});

test("the form needs an area, then sends no goal by default", () => {
  const onSave = vi.fn(async () => {});
  render(<ProfileForm catalogue={catalogue} profile={null} onSave={onSave} />);
  fireEvent.click(screen.getByRole("button"));
  expect(screen.getByText("Choose at least one area.")).toBeTruthy();
  fireEvent.click(screen.getByLabelText("Web"));
  fireEvent.click(screen.getByRole("button"));
  expect(onSave).toHaveBeenCalledWith({ interests: ["web"], known: [], goal: null, about: "" });
});

test("the map puts a skill to the right of what it needs", () => {
  const skills = skillsFor("web", catalogue.skills);
  const { positions } = place(skills);
  expect(skills.map((skill) => skill.id)).toEqual(["js", "react"]);
  expect(positions.react.x).toBeGreaterThan(positions.js.x);
});
