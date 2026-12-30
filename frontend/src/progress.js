// Streak and tree rules. Days are text such as "2026-12-30", in the time zone of the person.

export function dayText(date = new Date()) {
  const two = (number) => String(number).padStart(2, "0");
  return `${date.getFullYear()}-${two(date.getMonth() + 1)}-${two(date.getDate())}`;
}

// Day numbers make "the day before" easy, also across months and clock changes.
const dayNumber = (text) => Math.round(Date.parse(text + "T00:00:00Z") / 86400000);

export function getStreak(days, today = dayText()) {
  const numbers = [...new Set(days.map(dayNumber))].sort((a, b) => a - b);
  const now = dayNumber(today);
  const active = new Set(numbers);
  const doneToday = active.has(now);

  // Until the day is over, yesterday still counts.
  let current = 0;
  for (let day = doneToday ? now : now - 1; active.has(day); day--) current++;

  let longest = 0;
  let run = 0;
  numbers.forEach((day, index) => {
    run = day - 1 === numbers[index - 1] ? run + 1 : 1;
    longest = Math.max(longest, run);
  });
  const away = numbers.length ? now - numbers.at(-1) : 0;
  return { current, longest, doneToday, away, total: numbers.length };
}

export const STAGES = [
  { from: 0, name: "Seed" },
  { from: 1, name: "Sprout" },
  { from: 5, name: "Sapling" },
  { from: 15, name: "Young tree" },
  { from: 35, name: "Tall tree" },
  { from: 70, name: "Great tree" },
];

// One point for each active day, three for each finished course. Points never go down after a break.
export function getGrowth(days, completed) {
  const points = new Set(days).size + 3 * completed.length;
  const index = STAGES.findLastIndex((stage) => points >= stage.from);
  return { points, stage: STAGES[index], next: STAGES[index + 1] ?? null };
}
