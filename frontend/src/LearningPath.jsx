import { useState } from "react";

import * as api from "./api.js";
import GoalOptions from "./GoalOptions.jsx";
import Steps from "./Steps.jsx";
import { useData } from "./useData.js";

export function Meter({ have, total }) {
  return (
    <div className="flex items-center gap-3">
      <div className="h-2.5 w-44 overflow-hidden rounded-full bg-line">
        <div className="h-full bg-done" style={{ width: `${(100 * have) / total}%` }} />
      </div>
      <span>
        {have} of {total} skills
      </span>
    </div>
  );
}

export default function LearningPath({ catalogue, profile, onOpen, onComplete }) {
  // null means "nobody chose a goal here". The server then uses the profile.
  // Starting with a real goal instead would show the same path to everyone.
  const [chosen, setChosen] = useState(null);
  const { data, error } = useData(() => api.getPath(profile.id, chosen), [profile, chosen]);

  if (error) return <p role="alert">{error}</p>;
  if (!data) return <p className="text-soft">Loading…</p>;
  return (
    <>
      <h1 className="text-3xl font-bold tracking-tight">Your path to {data.name}</h1>
      <div className="mt-3 mb-8 flex flex-wrap items-center gap-x-8 gap-y-3">
        <label className="flex items-center gap-2">
          Goal
          <select
            value={data.goal}
            onChange={(event) => setChosen(event.target.value)}
            className="rounded-md border border-line bg-card px-3 py-1.5"
          >
            <GoalOptions catalogue={catalogue} />
          </select>
        </label>
        {data.skills.length > 1 && <Meter have={data.have.length} total={data.skills.length} />}
        <p className="text-soft">
          {data.steps.length} {data.steps.length === 1 ? "course" : "courses"} to go
        </p>
      </div>
      {data.steps.length === 0 && (
        <p className="rounded-lg bg-done-tint px-5 py-4 text-done">You have reached this goal. Choose another one.</p>
      )}
      <Steps steps={data.steps} catalogue={catalogue} onOpen={onOpen} onComplete={onComplete} />
    </>
  );
}
