import * as api from "./api.js";
import Course from "./Course.jsx";
import { useData } from "./useData.js";

export default function CourseList({ catalogue, profile, onComplete }) {
  const { data, error } = useData(() => api.getRecommendations(profile.id), [profile]);
  const name = (id) => catalogue.skills.find((skill) => skill.id === id).name;

  if (error) return <p role="alert">{error}</p>;
  if (!data) return <p className="text-soft">Loading…</p>;
  return (
    <>
      <h1 className="text-3xl font-bold tracking-tight">Courses for you</h1>
      <p className="mt-2 mb-6 max-w-prose text-soft">Ranked by your interests, what you wrote and what you already know.</p>
      {data.length === 0 && <p>You know everything we have in these areas. Add another area in your profile.</p>}
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {data.map((course) => (
          <li key={course.id}>
            <Course course={course} onComplete={onComplete}>
              {course.matches_text && <p>Close to what you wrote.</p>}
              <p>{course.missing.length ? `Learn first: ${course.missing.map(name).join(", ")}` : "You can start now."}</p>
            </Course>
          </li>
        ))}
      </ul>
      {profile.completed.length > 0 && <Done profile={profile} onComplete={onComplete} />}
    </>
  );
}

function Done({ profile, onComplete }) {
  const { data } = useData(api.getCourses, []);
  const done = (data ?? []).filter((course) => profile.completed.includes(course.id));
  return (
    <section className="mt-10">
      <h2 className="mb-3 text-xl font-semibold">Done</h2>
      <ul className="space-y-2">
        {done.map((course) => (
          <li key={course.id} className="flex items-center justify-between gap-4 rounded-md bg-done-tint px-4 py-2">
            {course.title}
            <button onClick={() => onComplete(course.id, false)} aria-label={`Undo ${course.title}`} className="underline">
              Undo
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
