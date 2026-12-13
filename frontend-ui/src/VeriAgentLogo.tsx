import React from "react";

export const VeriAgentLogo: React.FC<{ className?: string }> = ({ className = "h-8 w-8" }) => (
  <svg className={className} viewBox="0 0 64 64" fill="none" aria-label="VeriAgent Logo">
    <defs>
      <linearGradient id="vaHeaderGrad" x1="6" y1="6" x2="58" y2="58" gradientUnits="userSpaceOnUse">
        <stop offset="0%" stopColor="#4f46e5" />
        <stop offset="100%" stopColor="#06b6d4" />
      </linearGradient>
    </defs>
    <rect x="4" y="4" width="56" height="56" rx="16" fill="url(#vaHeaderGrad)" />
    <path d="M32 13L47 19.5V31.5C47 41.2 40.6 49.4 32 52C23.4 49.4 17 41.2 17 31.5V19.5L32 13Z" fill="#ffffff" fillOpacity="0.96" />
    <path d="M25.5 32.5L30 37L39.5 26.5" stroke="#4f46e5" strokeWidth="3.6" strokeLinecap="round" strokeLinejoin="round" />
    <circle cx="32" cy="19.5" r="2.2" fill="#06b6d4" />
  </svg>
);
