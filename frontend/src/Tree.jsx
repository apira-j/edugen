// A tree drawn from the progress. The same points always give the same tree.

const GROUND = 430;
const CENTER = 400;

// Random numbers that are the same at each visit.
function makeRandom(seed) {
  return () => {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  };
}

export function buildTree(points) {
  if (points < 1) return { branches: [], leaves: [] };
  const random = makeRandom(7);
  const size = Math.min(1, 0.22 + 0.78 * Math.sqrt(points / 70));
  const depth = Math.min(7, 1 + Math.floor(Math.sqrt(points) * 0.85));
  const branches = [];
  const leaves = [];

  function grow(x, y, angle, length, level) {
    const endX = x + Math.cos(angle) * length;
    const endY = y - Math.sin(angle) * length;
    const bend = (random() - 0.5) * length * 0.3;
    branches.push({
      path: `M${x.toFixed(1)} ${y.toFixed(1)} Q${((x + endX) / 2 + bend).toFixed(1)} ${((y + endY) / 2).toFixed(1)} ${endX.toFixed(1)} ${endY.toFixed(1)}`,
      width: Math.max(1.2, 24 * size * 0.62 ** level),
    });
    if (level >= Math.min(2, depth - 1)) {
      const count = level === depth - 1 ? 4 : 1;
      for (let i = 0; i < count; i++) {
        leaves.push({
          x: endX + (random() - 0.5) * 34 * size,
          y: endY + (random() - 0.5) * 30 * size,
          turn: random() * 360,
          size: 5 + random() * 5 + 3 * size,
          shade: Math.floor(random() * 3),
        });
      }
    }
    if (level === depth - 1) return;
    const spread = 0.38 + random() * 0.16;
    grow(endX, endY, angle + spread, length * (0.74 + random() * 0.1), level + 1);
    grow(endX, endY, angle - spread, length * (0.74 + random() * 0.1), level + 1);
    if (level > 0 && level < 4 && random() > 0.45) grow(endX, endY, angle + (random() - 0.5) * 0.3, length * 0.7, level + 1);
  }

  grow(CENTER, GROUND, Math.PI / 2, 112 * size, 0);
  return { branches, leaves };
}

const GREEN = ["#4f9a4a", "#6fb556", "#39804a"];
const AUTUMN = ["#d08a2e", "#bf6330", "#dcaa3f"];

export default function Tree({ points, fruits, resting, label }) {
  const { branches, leaves } = buildTree(points);
  const colours = resting ? AUTUMN : GREEN;
  const count = Math.min(fruits, 24, leaves.length);
  // Spread the fruits over the whole crown.
  const fruitSpots = Array.from({ length: count }, (_, i) => leaves[Math.floor(((i + 0.5) * leaves.length) / count)]);

  // Look closer at a small tree, so that it does not get lost.
  const zoom = Math.min(1, 0.4 + 0.6 * Math.sqrt(points / 50));
  const [width, height] = [800 * zoom, 500 * zoom];
  const bottom = GROUND + 30 + 40 * zoom;
  return (
    <svg
      viewBox={`${CENTER - width / 2} ${bottom - height} ${width} ${height}`}
      role="img"
      aria-label={label}
      className="my-4 block max-h-[64vh] w-full"
    >
      <ellipse cx={CENTER} cy={GROUND + 24} rx={330 * zoom} ry={12 + 20 * zoom} className="fill-done-tint" />
      {points < 1 && <ellipse cx={CENTER} cy={GROUND + 4} rx="9" ry="13" fill="#8a5a35" />}
      <g fill="none" stroke="#85593a" strokeLinecap="round">
        {branches.map((branch, index) => (
          <path key={index} d={branch.path} strokeWidth={branch.width} />
        ))}
      </g>
      {leaves.map((leaf, index) => (
        <ellipse
          key={index}
          cx={leaf.x}
          cy={leaf.y}
          rx={leaf.size}
          ry={leaf.size * 0.55}
          transform={`rotate(${leaf.turn} ${leaf.x} ${leaf.y})`}
          fill={colours[leaf.shade]}
        />
      ))}
      {fruitSpots.map((spot, index) => (
        <circle key={index} cx={spot.x} cy={spot.y + 7} r="7.5" fill="#d6453d" stroke="#fff" strokeOpacity="0.5" />
      ))}
    </svg>
  );
}
