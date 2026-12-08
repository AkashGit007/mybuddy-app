/**
 * A garment pattern piece (a front bodice, half, cut on the fold) drawn as SVG.
 * Decorative: it shows what the product is about at a glance.
 */
export default function PatternPiece() {
  return (
    <svg
      viewBox="0 0 360 520"
      role="img"
      aria-label="Illustration of a garment pattern piece with seam allowance and grainline"
      className="h-auto w-full max-w-md"
    >
      {/* piece fill */}
      <path
        d="M60 92 C96 92 128 74 140 38 L292 64 C270 112 262 158 254 200 L272 470 L60 470 Z"
        fill="#ffffff"
        fillOpacity="0.85"
      />
      {/* seam allowance */}
      <path
        d="M74 104 C104 104 134 88 150 56 L276 78 C256 122 248 164 240 208 L256 454 L74 454 Z"
        fill="none"
        stroke="var(--seam)"
        strokeWidth="1.5"
        strokeDasharray="6 5"
      />
      {/* cutting line, drawn on load */}
      <path
        className="piece-outline"
        pathLength={1}
        d="M60 92 C96 92 128 74 140 38 L292 64 C270 112 262 158 254 200 L272 470 L60 470 Z"
        fill="none"
        stroke="var(--ink)"
        strokeWidth="2.5"
        strokeLinejoin="round"
      />
      {/* notches on the side seam */}
      <path d="M263 300 l-9 0 M266 380 l-9 0" stroke="var(--ink)" strokeWidth="2" />
      {/* grainline */}
      <path
        d="M165 230 V410 M165 230 l-6 12 M165 230 l6 12 M165 410 l-6 -12 M165 410 l6 -12"
        fill="none"
        stroke="var(--ink)"
        strokeWidth="1.5"
      />
      <text x="176" y="326" fontSize="12" fill="var(--muted)">
        grain
      </text>
      {/* fold edge */}
      <text
        x="44"
        y="300"
        fontSize="12"
        fill="var(--muted)"
        textAnchor="middle"
        transform="rotate(-90 44 300)"
      >
        place on fold
      </text>
      <text x="165" y="170" fontSize="15" fill="var(--ink)" textAnchor="middle" fontWeight="600">
        Front
      </text>
      <text x="165" y="190" fontSize="12" fill="var(--muted)" textAnchor="middle">
        cut 1 on fold
      </text>
    </svg>
  );
}
