export function Logo({ className = "h-7 w-auto" }: { className?: string }) {
  return (
    <svg viewBox="0 0 140 32" fill="none" className={className} aria-label="AyudAI">
      {/* Mark */}
      <circle cx="14" cy="16" r="11" stroke="#006666" strokeWidth="2.4" />
      <path d="M9 18 L14 9 L19 18" stroke="#0a0a0a" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M11.2 14.6 L16.8 14.6" stroke="#006666" strokeWidth="2.4" strokeLinecap="round" />
      {/* Wordmark */}
      <text x="34" y="22" fontFamily="Fraunces, Georgia, serif" fontWeight="600" fontSize="20" fill="#0a0a0a" letterSpacing="-0.02em">
        Ayud<tspan fill="#006666">AI</tspan>
      </text>
    </svg>
  );
}
