/** Static, decorative landscape. The tree line is generated on the server. */
function Ridge({ base, color, scale }: { base: number; color: string; scale: number }) {
  const points = Array.from({ length: 185 }, (_, i) => {
    const x = 260 + i * 4;
    const y = base - 0.00065 * (x - 590) ** 2 + 6 * Math.sin(x / 29) + 3 * Math.sin(x / 18);
    const height = scale * (5 + 17 * Math.sin(i * 4.36) ** 2) * (1 + (x - 650) / 470);
    return { x, y, height };
  });
  return (
    <g fill={color}>
      <polygon points={points.map(({ x, y }) => x + "," + y).join(" ") + " 1000,260 260,260"} />
      {points.map(({ x, y, height }) => (
        <use key={x} href="#pine" transform={`translate(${x} ${y + 2}) scale(${height / 30})`} />
      ))}
    </g>
  );
}

export function FlightScene() {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 944 240"
      preserveAspectRatio="none"
      className="absolute inset-0 -z-10 h-full w-full max-sm:inset-auto max-sm:right-0 max-sm:bottom-0 max-sm:h-[55%] max-sm:w-[174%] max-sm:mask-t-from-80%"
    >
      <defs>
        <linearGradient id="sky" x2="0" y2="1">
          <stop stopColor="#afd6fc" />
          <stop offset=".79" stopColor="#fff9e9" />
        </linearGradient>
        <linearGradient id="mist">
          <stop stopColor="#eaf4ff" />
          <stop offset=".32" stopColor="#eaf4ff" stopOpacity=".99" />
          <stop offset=".64" stopColor="#eaf4ff" stopOpacity="0" />
        </linearGradient>
        <linearGradient id="wing" x2="1" y2="1">
          <stop stopColor="#549fff" />
          <stop offset="1" stopColor="#1146df" />
        </linearGradient>
        <path id="pine" d="M0 -30 -4 -17 -2 -18 -6 -9 -3 -10 -8 0 8 0 3 -10 6 -9 2 -18 4 -17Z" />
      </defs>
      <rect width="944" height="240" fill="url(#sky)" />
      <circle cx="832" cy="100" r="51" fill="#fff9df" opacity=".87" />
      <g fill="white" opacity=".7">
        <path d="M430 81q19 -8 36 -8 17 -29 47 -18 12 -2 22 11 21 -4 35 8l29 7Z" />
        <path d="M758 60q20 -8 39 -7 14 -18 30 -13 15 -20 42 -9 10 3 13 12 27 -3 46 8l16 8Z" />
        <path d="M638 124q21 -10 35 -7 15 -16 36 -9 15 8 21 7l25 9Z" />
      </g>
      <path
        fill="#b1d1ed"
        d="M260 212 457 132 490 148 575 110 636 152 698 132 728 151 803 105 824 117 863 87 944 139V240H260Z"
      />
      <path
        fill="#ecf6ff"
        d="m759 132 44 -27 21 12 39 -30 36 24 -34 -12 -4 8 -10 -1 -24 22 -23 -16 -5 6 -9 -2Z"
      />
      <path
        fill="#8fb9e4"
        d="M240 202 487 156 536 176 650 132 697 153 715 148 745 159 835 121 866 136 944 94V240H240Z"
      />
      <path
        fill="#739fda"
        d="m260 214 120 -23 135 -32 57 18 27 -6 68 18 91 -33 29 3 99 -41 58 12v110H260Z"
      />
      <path
        fill="#5585c5"
        d="m260 215 120 -15 78 -18 86 12 80 -25 61 24 115 -21 144 -47v115H260Z"
      />
      <Ridge base={233} color="#3767a8" scale={0.67} />
      <Ridge base={263} color="#214a83" scale={1.15} />
      <rect width="944" height="240" fill="url(#mist)" />
      <path
        d="M394 166C472 193 568 158 557 119C546 82 493 113 525 138C558 164 609 135 655 93"
        fill="none"
        stroke="#2462d9"
        strokeWidth="2"
        strokeLinecap="round"
        strokeDasharray="5 7"
      />
      <g transform="translate(621 19) rotate(-5 60 55)">
        <path fill="#133ca0" d="M32 59 39 99 132 8Z" />
        <path fill="#2e6ae9" d="M39 99 55 66 132 8Z" />
        <path fill="url(#wing)" d="m0 43 132 -35 -100 51Z" />
        <path fill="#d7eaff" d="m32 59 100 -51 -83 60 -10 31Z" />
        <path fill="url(#wing)" d="m46 68 86 -60 -45 91Z" />
      </g>
    </svg>
  );
}
