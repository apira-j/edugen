import { useState } from "react";

const toggle = (list, item) => (list.includes(item) ? list.filter((other) => other !== item) : [...list, item]);

function Choice({ checked, onChange, children }) {
  return (
    <label
      className={`cursor-pointer rounded-md border px-3 py-1.5 has-focus-visible:outline-3 has-focus-visible:outline-brand ${
        checked ? "border-brand bg-brand text-on-brand" : "border-line bg-card hover:border-brand"
      }`}
    >
      <input type="checkbox" className="sr-only" checked={checked} onChange={onChange} />
      {children}
    </label>
  );
}

export default function ProfileForm({ catalogue, profile, onSave }) {
  const [interests, setInterests] = useState(profile?.interests ?? []);
  const [known, setKnown] = useState(profile?.known ?? []);
  const [goal, setGoal] = useState(profile?.goal ?? null); // null: use the goal of the main interest
  const [about, setAbout] = useState(profile?.about ?? "");
  const [status, setStatus] = useState("");

  async function submit(event) {
    event.preventDefault();
    if (!interests.length) return setStatus("Choose at least one area.");
    setStatus("Saving…");
    try {
      await onSave({ interests, known, goal, about });
    } catch (problem) {
      setStatus(problem.message);
    }
  }

  const main = catalogue.areas.find((area) => area.id === interests[0]);
  const skillName = (id) => catalogue.skills.find((skill) => skill.id === id).name;

  return (
    <form onSubmit={submit} className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">{profile ? "Your profile" : "What do you want to learn?"}</h1>
        <p className="mt-2 max-w-prose text-soft">
          EduGen suggests courses and puts them in an order that starts from what you already know.
        </p>
      </div>

      <fieldset>
        <legend className="mb-2 font-semibold">Areas you like. The first one you choose is your main interest.</legend>
        <div className="flex flex-wrap gap-2">
          {catalogue.areas.map((area) => (
            <Choice key={area.id} checked={interests.includes(area.id)} onChange={() => setInterests(toggle(interests, area.id))}>
              {area.name}
              {interests[0] === area.id && " (main)"}
            </Choice>
          ))}
        </div>
      </fieldset>

      <fieldset>
        <legend className="mb-2 font-semibold">Skills you already have</legend>
        <div className="space-y-3">
          {catalogue.areas.map((area) => (
            <div key={area.id} className="grid gap-2 sm:grid-cols-[11rem_1fr]">
              <span className="text-soft sm:pt-1.5">{area.name}</span>
              <div className="flex flex-wrap gap-2 text-sm">
                {catalogue.skills
                  .filter((skill) => skill.area === area.id)
                  .map((skill) => (
                    <Choice key={skill.id} checked={known.includes(skill.id)} onChange={() => setKnown(toggle(known, skill.id))}>
                      {skill.name}
                    </Choice>
                  ))}
              </div>
            </div>
          ))}
        </div>
      </fieldset>

      <div className="grid gap-6 sm:grid-cols-2">
        <label className="block">
          <span className="mb-2 block font-semibold">Goal</span>
          <select
            value={goal ?? ""}
            onChange={(event) => setGoal(event.target.value || null)}
            className="w-full rounded-md border border-line bg-card px-3 py-2"
          >
            <option value="">{main ? `${skillName(main.goal)}, from your main interest` : "From your main interest"}</option>
            {catalogue.skills.map((skill) => (
              <option key={skill.id} value={skill.id}>
                {skill.name}
              </option>
            ))}
          </select>
        </label>
        <label className="block">
          <span className="mb-2 block font-semibold">In your own words (optional)</span>
          <input
            value={about}
            onChange={(event) => setAbout(event.target.value)}
            maxLength={300}
            placeholder="I want to build a chatbot for students"
            className="w-full rounded-md border border-line bg-card px-3 py-2"
          />
        </label>
      </div>

      <div className="flex items-center gap-4">
        <button disabled={status === "Saving…"} className="rounded-md bg-brand px-5 py-2.5 font-semibold text-on-brand disabled:opacity-60">
          {profile ? "Save changes" : "Show my courses"}
        </button>
        <span role="status">{status}</span>
      </div>
    </form>
  );
}
