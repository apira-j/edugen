const LEVELS = { 1: "Beginner", 2: "Intermediate", 3: "Advanced" };

export default function Course({ course, children, onComplete }) {
  return (
    <article className="flex h-full flex-col rounded-lg border border-line bg-card p-5">
      <h3 className="text-lg leading-snug font-semibold">{course.title}</h3>
      <p className="mt-1 text-sm text-soft">
        {LEVELS[course.level]}, {course.hours} hours
      </p>
      <p className="mt-3">{course.description}</p>
      <div className="mt-3 mb-4 text-sm text-soft">{children}</div>
      <button
        onClick={() => onComplete(course.id, true)}
        className="mt-auto self-start rounded-md border border-line px-3 py-1.5 text-sm font-medium hover:border-brand"
      >
        Mark as done
      </button>
    </article>
  );
}
