import { useEffect, useState } from "react";

import * as api from "./api.js";
import CourseList from "./CourseList.jsx";
import Explore from "./Explore.jsx";
import Flame from "./Flame.jsx";
import JobMatch from "./JobMatch.jsx";
import LearningPath from "./LearningPath.jsx";
import ProfileForm from "./ProfileForm.jsx";
import Progress from "./Progress.jsx";
import { dayText, getStreak } from "./progress.js";
import SkillMap from "./SkillMap.jsx";
import * as storage from "./storage.js";

const TABS = {
  courses: "For you",
  path: "Learning path",
  job: "Job match",
  explore: "All courses",
  map: "Skill map",
  tree: "My tree",
  profile: "Profile",
};

export default function App() {
  const [catalogue, setCatalogue] = useState(null);
  const [profile, setProfile] = useState(null);
  const [tab, setTab] = useState("courses");
  const [skill, setSkill] = useState(""); // the filter of "All courses"
  const [ad, setAd] = useState(""); // the job ad, kept while changing tabs
  const [demo, setDemo] = useState(storage.isDemo); // a profile with made-up progress
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api.getCatalogue(), storage.loadProfile()])
      .then(async ([data, found]) => {
        // A link that ends with ?demo opens the demo, but never replaces a saved profile.
        if (!found && new URLSearchParams(location.search).has("demo")) await startDemo();
        else setProfile(found);
        setCatalogue(data);
      })
      .catch((problem) => setError(problem.message));
  }, []);

  useEffect(() => {
    if (profile) storage.keepCopy(profile, demo);
  }, [profile, demo]);

  async function startDemo() {
    const created = await api.createDemo(dayText());
    setDemo(true);
    setProfile(created);
    setTab("path");
  }

  function leaveDemo() {
    storage.forget();
    setDemo(false);
    setProfile(null);
    setAd("");
    setTab("courses");
  }

  async function save(data) {
    setProfile(await (profile ? api.updateProfile(profile.id, data) : api.createProfile(data)));
    setTab("courses");
  }

  async function change(action) {
    try {
      setProfile(await action());
      setError("");
    } catch (problem) {
      setError(problem.message);
    }
  }

  const study = () => {
    if (!profile.days.includes(dayText())) change(() => api.addDay(profile.id, dayText()));
  };

  const complete = (course, done) =>
    change(async () => {
      const changed = await api.setCompleted(profile.id, course, done);
      return done ? api.addDay(profile.id, dayText()) : changed;
    });

  const page = () => {
    if (!catalogue) return error ? null : <p className="text-soft">Loading… The first visit can take a minute.</p>;
    if (!profile) return <ProfileForm key="new" catalogue={catalogue} profile={null} onSave={save} onDemo={startDemo} />;
    if (tab === "profile") return <ProfileForm key="edit" catalogue={catalogue} profile={profile} onSave={save} />;
    const shared = { catalogue, profile, onOpen: study, onComplete: complete };
    if (tab === "path") return <LearningPath {...shared} />;
    if (tab === "job") return <JobMatch {...shared} ad={ad} onAd={setAd} />;
    if (tab === "explore") return <Explore {...shared} skill={skill} onSkill={setSkill} />;
    if (tab === "tree") return <Progress profile={profile} onStudy={study} />;
    if (tab === "map") {
      const showCourses = (id) => {
        setSkill(id);
        setTab("explore");
      };
      return <SkillMap {...shared} onSkill={showCourses} />;
    }
    return <CourseList {...shared} />;
  };

  const streak = profile && getStreak(profile.days);
  return (
    <div className="min-h-screen px-5 pb-16 lg:px-10">
      <header className="flex flex-wrap items-center gap-x-8 gap-y-3 py-6">
        <span className="text-xl font-bold tracking-tight text-brand">EduGen</span>
        {profile && (
          <>
            <nav className="order-last flex w-full gap-1 overflow-x-auto lg:order-none lg:w-auto">
              {Object.entries(TABS).map(([key, label]) => (
                <button
                  key={key}
                  onClick={() => {
                    if (key === "explore") setSkill("");
                    setTab(key);
                  }}
                  aria-current={tab === key ? "page" : undefined}
                  className={`shrink-0 rounded-md px-3 py-1.5 ${tab === key ? "bg-brand text-on-brand" : "hover:bg-tint"}`}
                >
                  {label}
                </button>
              ))}
            </nav>
            <button
              onClick={() => setTab("tree")}
              aria-label={`Streak: ${streak.current} days`}
              title={streak.doneToday ? "Done for today" : "Study today to keep your streak"}
              className="ml-auto flex items-center gap-1.5 rounded-md px-3 py-1.5 text-lg font-bold tabular-nums hover:bg-tint"
            >
              <Flame lit={streak.doneToday} size={24} />
              {streak.current}
            </button>
          </>
        )}
      </header>
      {demo && profile && (
        <p className="mb-6 flex flex-wrap items-center gap-x-4 gap-y-2 rounded-md bg-tint px-4 py-2.5">
          This is a demo profile. Its progress is made up.
          <button onClick={leaveDemo} className="font-semibold underline">
            Create my own profile
          </button>
        </p>
      )}
      {error && (
        <p role="alert" className="mb-4 rounded-md border border-line bg-card px-4 py-3">
          {error}
        </p>
      )}
      <main>{page()}</main>
    </div>
  );
}
