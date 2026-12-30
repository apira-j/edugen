import { useState } from "react";

import * as api from "./api.js";
import { Meter } from "./LearningPath.jsx";
import Steps from "./Steps.jsx";
import { useData } from "./useData.js";

export default function JobMatch({ catalogue, profile, ad, onAd, onOpen, onComplete }) {
  const [text, setText] = useState(ad);
  const { data, error } = useData(() => (ad ? api.matchJob(profile.id, ad) : Promise.resolve(null)), [profile, ad]);
  const name = (id) => catalogue.skills.find((skill) => skill.id === id).name;
  const total = data ? data.have.length + data.missing.length : 0;

  const list = (title, skills, style) =>
    skills.length > 0 && (
      <div>
        <h3 className="mb-2 font-semibold">{title}</h3>
        <ul className="flex flex-wrap gap-2">
          {skills.map((skill) => (
            <li key={skill} title={`Found in the ad: ${data.found[skill].join(", ")}`} className={`rounded-md px-3 py-1.5 ${style}`}>
              {name(skill)}
            </li>
          ))}
        </ul>
      </div>
    );

  return (
    <>
      <h1 className="text-3xl font-bold tracking-tight">Match a job ad</h1>
      <p className="mt-2 mb-6 max-w-prose text-soft">
        Paste an internship or job ad, in English or French. EduGen finds the skills it asks for and shows what to learn first.
      </p>
      <div className="grid gap-8 lg:grid-cols-2">
        <form
          onSubmit={(event) => {
            event.preventDefault();
            onAd(text.trim());
          }}
        >
          <textarea
            value={text}
            onChange={(event) => setText(event.target.value)}
            aria-label="Job ad"
            maxLength={20000}
            required
            placeholder="Paste the job ad here"
            className="block h-64 w-full resize-y rounded-lg border border-line bg-card p-4"
          />
          <button className="mt-3 rounded-md bg-brand px-5 py-2.5 font-semibold text-on-brand">Compare with my skills</button>
        </form>
        <div aria-live="polite" className="space-y-5">
          {error && <p>{error}</p>}
          {data && total === 0 && <p>No known skill was found in this text. Paste the part of the ad that lists the requirements.</p>}
          {data && total > 0 && (
            <>
              <h2 className="text-2xl font-semibold">You match {Math.round((100 * data.have.length) / total)}%</h2>
              <Meter have={data.have.length} total={total} />
              {list("You have", data.have, "bg-done-tint text-done")}
              {list("To learn", data.missing, "bg-tint")}
            </>
          )}
        </div>
      </div>
      {data?.steps.length > 0 && (
        <section className="mt-10">
          <h2 className="mb-5 text-2xl font-semibold">Courses that close the gap</h2>
          <Steps steps={data.steps} catalogue={catalogue} onOpen={onOpen} onComplete={onComplete} />
        </section>
      )}
    </>
  );
}
