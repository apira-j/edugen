import { useState } from "react";

import * as api from "./api.js";
import Course from "./Course.jsx";
import { useData } from "./useData.js";

export default function LearningPath({ catalogue, profile, onComplete }) {
  // null means "nobody chose a goal here". The server then uses the profile.
  // Starting with a real skill instead would show the same path to everyone.
  const [chosen, setChosen] = useState(null);
  const { data, error } = useData(() => api.getPath(profile.id, chosen), [profile, chosen]);
  const name = (id) => catalogue.skills.find((skill) => skill.id === id).name;

  if (error) return <p role="alert">{error}</p>;
  if (!data) return <p className="text-soft">Loading…</p>;
  return (
    <>
      <h1 className="text-3xl font-bold tracking-tight">Your path to {name(data.goal)}</h1>
      <div className="mt-3 mb-8 flex flex-wrap items-center gap-x-6 gap-y-3">
        <p className="text-soft">
          {data.steps.length} {data.steps.length === 1 ? "course" : "courses"}, {data.hours} hours
        </p>
        <label className="flex items-center gap-2">
          Goal
          <select
            value={data.goal}
            onChange={(event) => setChosen(event.target.value)}
            className="rounded-md border border-line bg-card px-3 py-1.5"
          >
            {catalogue.skills.map((skill) => (
              <option key={skill.id} value={skill.id}>
                {skill.name}
              </option>
            ))}
          </select>
        </label>
      </div>
      {data.steps.length === 0 && <p className="rounded-lg bg-done-tint px-5 py-4 text-done">You have this skill. Choose another goal.</p>}
      <ol>
        {data.steps.map((course, index) => (
          <li key={course.id} className="relative grid grid-cols-[2.5rem_1fr] gap-4 pb-5">
            {index < data.steps.length - 1 && <span className="absolute top-10 bottom-0 left-5 w-px bg-line" />}
            <span className="grid size-10 place-items-center rounded-full bg-brand font-semibold text-on-brand">{index + 1}</span>
            <Course course={course} onComplete={onComplete}>
              Teaches {course.teaches.map(name).join(", ")}
            </Course>
          </li>
        ))}
      </ol>
    </>
  );
}
