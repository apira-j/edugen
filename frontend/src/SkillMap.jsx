import { useState } from "react";

const WIDTH = 190;
const HEIGHT = 44;
const GAP_X = 60;
const GAP_Y = 18;

// The skills of an area, plus everything they need from other areas.
export function skillsFor(area, skills) {
  const byId = Object.fromEntries(skills.map((skill) => [skill.id, skill]));
  const found = new Set();
  const add = (id) => {
    if (found.has(id)) return;
    found.add(id);
    byId[id].requires.forEach(add);
  };
  skills.filter((skill) => skill.area === area).forEach((skill) => add(skill.id));
  return skills.filter((skill) => found.has(skill.id));
}

// One column per depth: a skill is always to the right of what it needs.
export function place(skills) {
  const rows = {};
  const positions = {};
  for (const skill of skills) {
    const row = rows[skill.depth] ?? 0;
    rows[skill.depth] = row + 1;
    positions[skill.id] = { x: skill.depth * (WIDTH + GAP_X) + 2, y: row * (HEIGHT + GAP_Y) + 2 };
  }
  const columns = Math.max(...skills.map((skill) => skill.depth)) + 1;
  return {
    positions,
    width: columns * (WIDTH + GAP_X) - GAP_X + 4,
    height: Math.max(...Object.values(rows)) * (HEIGHT + GAP_Y) - GAP_Y + 4,
  };
}

const STYLES = {
  known: { box: "fill-done-tint stroke-done", label: "You have it" },
  ready: { box: "fill-tint stroke-brand", label: "You can start now" },
  later: { box: "fill-card stroke-line", label: "Needs another skill first" },
};

export default function SkillMap({ catalogue, profile, onSkill }) {
  const [area, setArea] = useState(null); // null: the main interest
  const shown = area ?? profile.interests[0];
  const skills = skillsFor(shown, catalogue.skills);
  const { positions, width, height } = place(skills);
  const known = new Set(profile.skills);
  const status = (skill) =>
    known.has(skill.id) ? "known" : skill.requires.every((id) => known.has(id)) ? "ready" : "later";

  return (
    <>
      <h1 className="text-3xl font-bold tracking-tight">Skill map</h1>
      <div className="mt-3 mb-6 flex flex-wrap items-center gap-x-6 gap-y-3">
        <label className="flex items-center gap-2">
          Area
          <select value={shown} onChange={(event) => setArea(event.target.value)} className="rounded-md border border-line bg-card px-3 py-1.5">
            {catalogue.areas.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}
              </option>
            ))}
          </select>
        </label>
        {Object.entries(STYLES).map(([key, { box, label }]) => (
          <span key={key} className="flex items-center gap-2 text-sm">
            <svg width="16" height="16" aria-hidden="true">
              <rect x="1" y="1" width="14" height="14" rx="3" strokeWidth="1.5" className={box} />
            </svg>
            {label}
          </span>
        ))}
      </div>
      <p className="mb-3 text-soft">Click a skill to see its courses.</p>
      <div className="overflow-x-auto rounded-lg border border-line bg-card p-5">
        <svg
          viewBox={`0 0 ${width} ${height}`}
          style={{ minWidth: width * 0.8, maxWidth: width * 1.5 }}
          className="mx-auto w-full"
          role="group"
          aria-label="Skills and what they need"
        >
          {skills.flatMap((skill) =>
            skill.requires.map((id) => {
              const from = positions[id];
              const to = positions[skill.id];
              const [x1, y1, x2, y2] = [from.x + WIDTH, from.y + HEIGHT / 2, to.x, to.y + HEIGHT / 2];
              return (
                <path
                  key={id + skill.id}
                  d={`M${x1} ${y1} C${x1 + GAP_X / 2} ${y1} ${x2 - GAP_X / 2} ${y2} ${x2} ${y2}`}
                  className={`fill-none ${known.has(id) ? "stroke-done" : "stroke-soft"}`}
                  strokeWidth="1.5"
                  opacity="0.6"
                />
              );
            }),
          )}
          {skills.map((skill) => {
            const { x, y } = positions[skill.id];
            const { box, label } = STYLES[status(skill)];
            return (
              <g
                key={skill.id}
                role="button"
                tabIndex={0}
                className="cursor-pointer"
                onClick={() => onSkill(skill.id)}
                onKeyDown={(event) => event.key === "Enter" && onSkill(skill.id)}
              >
                <title>{`${skill.name}: ${label}. Show ${skill.courses} courses`}</title>
                <rect x={x} y={y} width={WIDTH} height={HEIGHT} rx="8" strokeWidth="1.5" className={box} />
                <text x={x + WIDTH / 2} y={y + HEIGHT / 2} dominantBaseline="central" textAnchor="middle" fontSize="13" className="fill-ink">
                  {skill.name}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </>
  );
}
