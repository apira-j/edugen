import { useEffect, useState } from "react";

import * as api from "./api.js";
import Course from "./Course.jsx";
import { GRID } from "./CourseList.jsx";
import { useData } from "./useData.js";

const PAGE = 48;

export default function Explore({ catalogue, profile, skill, onSkill, onOpen, onComplete }) {
  const [typed, setTyped] = useState("");
  const [search, setSearch] = useState("");
  const [projects, setProjects] = useState(true);
  const [limit, setLimit] = useState(PAGE);

  useEffect(() => {
    // Wait for a short pause in the typing before searching.
    const timer = setTimeout(() => setSearch(typed), 300);
    return () => clearTimeout(timer);
  }, [typed]);
  useEffect(() => setLimit(PAGE), [search, skill, projects]);

  const { data, error } = useData(
    async () => {
      const pages = [];
      for (let offset = 0; offset < limit; offset += PAGE) {
        pages.push(api.getCourses({ search, skill, projects, offset, limit: PAGE }));
      }
      const results = await Promise.all(pages);
      return { total: results[0].total, courses: results.flatMap((page) => page.courses) };
    },
    [search, skill, projects, limit],
  );

  return (
    <>
      <h1 className="text-3xl font-bold tracking-tight">All courses</h1>
      <div className="mt-4 mb-6 flex flex-wrap items-center gap-x-6 gap-y-3">
        <input
          type="search"
          value={typed}
          onChange={(event) => setTyped(event.target.value)}
          aria-label="Search courses"
          placeholder="Search, for example: neural networks"
          maxLength={300}
          className="w-full max-w-md rounded-md border border-line bg-card px-3 py-2"
        />
        <label className="flex items-center gap-2">
          Skill
          <select value={skill} onChange={(event) => onSkill(event.target.value)} className="rounded-md border border-line bg-card px-3 py-2">
            <option value="">All</option>
            {catalogue.skills.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name} ({item.courses})
              </option>
            ))}
          </select>
        </label>
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={projects} onChange={(event) => setProjects(event.target.checked)} className="size-4 accent-brand" />
          Show short projects
        </label>
        {data && (
          <p role="status" className="text-soft">
            {data.total} {data.total === 1 ? "course" : "courses"}
          </p>
        )}
      </div>
      {error && <p role="alert">{error}</p>}
      {data?.total === 0 && <p>Nothing found. Try other words or another skill.</p>}
      <ul className={GRID}>
        {data?.courses.map((course) => (
          <li key={course.id}>
            <Course course={course} done={profile.completed.includes(course.id)} onOpen={onOpen} onComplete={onComplete} />
          </li>
        ))}
      </ul>
      {data && data.courses.length < data.total && (
        <button onClick={() => setLimit(limit + PAGE)} className="mx-auto mt-8 block rounded-md border border-line bg-card px-5 py-2.5 font-medium hover:border-brand">
          Show more
        </button>
      )}
    </>
  );
}
