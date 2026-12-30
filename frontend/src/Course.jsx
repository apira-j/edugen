const LEVELS = { 1: "Beginner", 2: "Intermediate", 3: "Advanced" };

export default function Course({ course, done, children, onOpen, onComplete }) {
  const site = new URL(course.url).hostname.replace("www.", "");
  return (
    <article className="relative flex h-full flex-col rounded-lg border border-line bg-card p-5 hover:border-brand">
      <p className="text-sm text-soft">{course.provider}</p>
      <h3 className="mt-1 text-lg leading-snug font-semibold">
        {/* The link covers the whole card. The buttons below stay above it. */}
        <a
          href={course.url}
          target="_blank"
          rel="noreferrer"
          onClick={onOpen}
          className="after:absolute after:inset-0 after:rounded-lg hover:underline"
        >
          {course.title}
        </a>
      </h3>
      <p className="mt-1 text-sm text-soft">
        {course.project ? "Short project, " : ""}
        {course.project ? LEVELS[course.level].toLowerCase() : LEVELS[course.level]}
        {course.rating && `, rated ${course.rating.toFixed(1)}`}
      </p>
      <p className="mt-3">{course.description}</p>
      <div className="mt-3 mb-4 text-sm text-soft">{children}</div>
      <div className="mt-auto flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
        <span className="font-medium text-brand" aria-hidden="true">
          Open on {site} ↗
        </span>
        <button
          onClick={() => onComplete(course.id, !done)}
          className="relative z-10 rounded-md border border-line px-3 py-1.5 font-medium hover:border-brand"
        >
          {done ? "Undo" : "Mark as done"}
        </button>
        {course.source === "Kaggle" && (
          <a
            href={`https://www.coursera.org/search?query=${encodeURIComponent(course.title)}`}
            target="_blank"
            rel="noreferrer"
            className="relative z-10 text-soft underline"
          >
            Page moved?
          </a>
        )}
      </div>
    </article>
  );
}
