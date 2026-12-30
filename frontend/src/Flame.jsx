export default function Flame({ lit, size = 20 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
      <path
        d="M12 1.5c1 4-5.5 6.8-5.5 13A5.7 5.7 0 0 0 12 21.5a5.7 5.7 0 0 0 5.6-6c0-3.2-1.9-4.7-2.4-7.2-1 .8-1.5 1.8-1.5 3C12.300 9 13.500 5 12 1.500Z"
        fill={lit ? "#f0762b" : "none"}
        stroke={lit ? "#f0762b" : "currentColor"}
        strokeWidth="1.8"
        strokeLinejoin="round"
      />
      {lit && <path d="M12 12.500c.3 2-2.300 2.800-2.300 5a2.300 2.300 0 0 0 4.600 0c0-1.900-1.500-2.800-2.300-5Z" fill="#ffd35c" />}
    </svg>
  );
}
