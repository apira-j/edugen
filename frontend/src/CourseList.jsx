import * as api from "./api.js";
import Course from "./Course.jsx";
import { useData } from "./useData.js";

export const GRID = "grid grid-cols-[repeat(auto-fill,minmax(min(100%,19rem),1fr))] gap-5";

export default function CourseList({ catalogue, profile, onOpen, onComplete }) {
  const { data, error } = useData(
    () => Promise.all([api.getRecommendations(profile.id), api.getCompleted(profile.id)]),
    [profile],
  );
  const name = (id) => catalogue.skills.find((skill) => skill.id === id).name;

  if (error) return <p role="alert">{error}</p>;
  if (!data) return <p className="text-soft">Loading…</p>;
  const [courses, done] = data;
  return (
    <>
      <h1 className="text-3xl font-bold tracking-tight">Courses for you</h1>
      <p className="mt-2 mb-6 max-w-prose text-soft">
        The best matches out of {catalogue.total} courses, ranked by your goal, your interests and what you already know.
      </p>
      {courses.length === 0 && <p>You know everything we have in these areas. Add another area in your profile.</p>}
      <ul className={GRID}>
        {courses.map((course) => (
          <li key={course.id}>
            <Course course={course} onOpen={onOpen} onComplete={onComplete}>
              {course.for_goal && <p>Part of your goal: {course.teaches.map(name).join(", ")}</p>}
              {course.matches_text && <p>Close to what you wrote.</p>}
              <p>{course.missing.length ? `Learn first: ${course.missing.map(name).join(", ")}` : "You can start now."}</p>
            </Course>
          </li>
        ))}
      </ul>
      {done.length > 0 && (
        <section className="mt-10">
          <h2 className="mb-3 text-xl font-semibold">Finished</h2>
          <ul className="grid gap-2 md:grid-cols-2 xl:grid-cols-3">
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
      )}
    </>
  );
}
