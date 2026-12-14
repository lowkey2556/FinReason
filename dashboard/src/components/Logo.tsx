/** FinReason mark (assets/logo.svg, verbatim). Gold full stop: the one sanctioned use of gold outside grpo_small. */
export function Logo({ className = "h-7 w-7" }: { className?: string }) {
  return (
    <svg viewBox="0 0 64 64" aria-hidden className={className}>
      {/* --logo-outline is #3a5050 in dark mode (the dark-background variant), invisible in light mode */}
      <rect width="64" height="64" rx="14" fill="#2a3f3f" stroke="var(--logo-outline)" />
      <g transform="translate(2.5 0)">
        <path
          d="M19 50 V22 a6 6 0 0 1 6-6 h3"
          fill="none"
          stroke="#467750"
          strokeWidth="6"
          strokeLinecap="round"
        />
        <path d="M13 29 H26" stroke="#467750" strokeWidth="5" strokeLinecap="round" />
        <path
          d="M32 50 V34 a6 6 0 0 1 6-6 h1"
          fill="none"
          stroke="#89c07e"
          strokeWidth="6"
          strokeLinecap="round"
        />
        <circle cx="42.5" cy="47.5" r="5.5" fill="#f0cd6e" />
      </g>
    </svg>
  );
}
