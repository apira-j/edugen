import Course from "./Course.jsx";

// A list of courses to take in order.
export default function Steps({ steps, catalogue, onOpen, onComplete }) {
  const name = (id) => catalogue.skills.find((skill) => skill.id === id).name;
  return (
    <ol className="grid grid-cols-[repeat(auto-fill,minmax(min(100%,19rem),1fr))] gap-x-5 gap-y-7">
      {steps.map((course, index) => (
        <li key={course.id} className="flex flex-col">
          <div className="mb-2 flex items-center gap-3">
            <span className="grid size-9 shrink-0 place-items-center rounded-full bg-brand font-semibold text-on-brand">{index + 1}</span>
            <span className="font-semibold">{name(course.for_skill)}</span>
          </div>
          <div className="grow">
            <Course course={course} onOpen={onOpen} onComplete={onComplete} />
          </div>
        </li>
      ))}
    </ol>
  );
}
