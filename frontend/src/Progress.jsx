import Flame from "./Flame.jsx";
import { dayText, getGrowth, getStreak } from "./progress.js";
import Tree from "./Tree.jsx";

const plural = (count, word) => `${count} ${word}${count === 1 ? "" : "s"}`;

export default function Progress({ profile, onStudy }) {
  const streak = getStreak(profile.days);
  const { points, stage, next } = getGrowth(profile.days, profile.completed);
  const resting = streak.away > 2;
  const active = new Set(profile.days);
  const lastDays = Array.from({ length: 14 }, (_, index) => {
    const date = new Date();
    date.setDate(date.getDate() - 13 + index);
    return date;
  });

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_22rem]">
      <section className="rounded-lg border border-line bg-card p-6">
        <h1 className="text-3xl font-bold tracking-tight">Your tree: {stage.name}</h1>
        <p className="mt-2 text-soft">
          {resting
            ? "Its leaves turned orange while you were away. Study today and they turn green again."
            : next
              ? `${plural(next.from - points, "point")} until it becomes a ${next.name.toLowerCase()}.`
              : "It has reached its full size."}
        </p>
        <Tree
          points={points}
          fruits={profile.completed.length}
          resting={resting}
          label={`${stage.name} with ${plural(profile.completed.length, "fruit")}`}
        />
        <p className="text-soft">A day of learning gives 1 point. A finished course gives 3 points and a fruit.</p>
      </section>

      <section className="self-start rounded-lg border border-line bg-card p-6">
        <div className="flex items-center gap-3">
          <Flame lit={streak.doneToday} size={52} />
          <p className="text-5xl font-bold tabular-nums">{streak.current}</p>
          <p className="leading-tight">
            day
            <br />
            streak
          </p>
        </div>
        <p className="mt-4">
          {streak.doneToday
            ? "Done for today. Come back tomorrow to keep it."
            : streak.current
              ? "Study today, or the streak goes back to zero tonight."
              : "Open a course or finish one to start a streak."}
        </p>
        {!streak.doneToday && (
          <button onClick={onStudy} className="mt-4 rounded-md bg-brand px-4 py-2 font-semibold text-on-brand">
            I studied today
          </button>
        )}
        <h2 className="mt-7 mb-2 font-semibold">Last 14 days</h2>
        <ol className="grid grid-cols-7 gap-1.5">
          {lastDays.map((date) => {
            const text = dayText(date);
            const done = active.has(text);
            return (
              <li
                key={text}
                aria-label={`${date.toLocaleDateString("en-GB", { day: "numeric", month: "long" })}: ${done ? "studied" : "no activity"}`}
                className={`grid aspect-square place-items-center rounded-md text-sm tabular-nums ${
                  done ? "bg-flame font-semibold text-black" : "bg-paper text-soft"
                }`}
              >
                {date.getDate()}
              </li>
            );
          })}
        </ol>
        <dl className="mt-6 space-y-1">
          {[
            ["Longest streak", plural(streak.longest, "day")],
            ["Days of learning", streak.total],
            ["Courses finished", profile.completed.length],
          ].map(([name, value]) => (
            <div key={name} className="flex justify-between gap-4">
              <dt className="text-soft">{name}</dt>
              <dd className="font-medium">{value}</dd>
            </div>
          ))}
        </dl>
      </section>
    </div>
  );
}
