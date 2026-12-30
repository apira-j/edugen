import { useEffect, useState } from "react";

import * as api from "./api.js";
import CourseList from "./CourseList.jsx";
import LearningPath from "./LearningPath.jsx";
import ProfileForm from "./ProfileForm.jsx";
import SkillMap from "./SkillMap.jsx";

const TABS = { courses: "For you", path: "Learning path", map: "Skill map", profile: "Profile" };

// The browser only remembers which profile is yours. The profile itself is in the database.
const memory = {
  get: () => {
    try {
      return localStorage.getItem("edugen-profile");
    } catch {
      return null;
    }
  },
  set: (id) => {
    try {
      localStorage.setItem("edugen-profile", id);
    } catch {
      // Private browsing: the profile is lost when the page closes.
    }
  },
};

export default function App() {
  const [catalogue, setCatalogue] = useState(null);
  const [profile, setProfile] = useState(null);
  const [tab, setTab] = useState("courses");
  const [error, setError] = useState("");

  useEffect(() => {
    const id = memory.get();
    const saved = id
      ? api.getProfile(id).catch((problem) => {
          if (problem.status === 404) return null; // the database was reset
          throw problem;
        })
      : null;
    Promise.all([api.getCatalogue(), saved])
      .then(([data, found]) => {
        setProfile(found);
        setCatalogue(data);
      })
      .catch((problem) => setError(problem.message));
  }, []);

  async function save(data) {
    const saved = await api.saveProfile(data, profile?.id);
    memory.set(saved.id);
    setProfile(saved);
    setTab("courses");
  }

  async function complete(course, done) {
    try {
      setProfile(await api.setCompleted(profile.id, course, done));
      setError("");
    } catch (problem) {
      setError(problem.message);
    }
  }

  const page = () => {
    if (!catalogue) return error ? null : <p className="text-soft">Loading…</p>;
    if (!profile || tab === "profile") return <ProfileForm catalogue={catalogue} profile={profile} onSave={save} />;
    const shared = { catalogue, profile, onComplete: complete };
    if (tab === "path") return <LearningPath {...shared} />;
    if (tab === "map") return <SkillMap {...shared} />;
    return <CourseList {...shared} />;
  };

  return (
    <div className="mx-auto max-w-5xl px-5 pb-16">
      <header className="flex flex-wrap items-center justify-between gap-x-8 gap-y-3 py-6">
        <span className="text-xl font-bold tracking-tight text-brand">EduGen</span>
        {profile && (
          <nav className="flex flex-wrap gap-1">
            {Object.entries(TABS).map(([key, label]) => (
              <button
                key={key}
                onClick={() => setTab(key)}
                aria-current={tab === key ? "page" : undefined}
                className={`rounded-md px-3 py-1.5 ${tab === key ? "bg-brand text-on-brand" : "hover:bg-tint"}`}
              >
                {label}
              </button>
            ))}
          </nav>
        )}
      </header>
      {error && (
        <p role="alert" className="mb-4 rounded-md border border-line bg-card px-4 py-3">
          {error}
        </p>
      )}
      <main>{page()}</main>
    </div>
  );
}
