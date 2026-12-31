import React from 'react'

/**
 * Custom EcoCity AI brand SVG emblem:
 * Combines a circular recycling loop with a smart city skyline.
 */
export default function EcoCityLogo({ className = 'w-9 h-9' }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 64 64"
      fill="none"
      className={className}
      role="img"
      aria-label="EcoCity AI Logo"
    >
      <defs>
        <linearGradient id="ecoLogoGrad" x1="4" y1="4" x2="60" y2="60" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#22c55e" />
          <stop offset="100%" stopColor="#14532d" />
        </linearGradient>
      </defs>
      <rect x="2" y="2" width="60" height="60" rx="16" fill="url(#ecoLogoGrad)" />
      {/* Upper recycling arrow */}
      <path
        d="M17.5 34.5C16.2 26.2 21.5 18.2 29.8 16.4C35.8 15.1 41.9 17.6 45.4 22.4"
        stroke="#dcfce7"
        strokeWidth="3.2"
        strokeLinecap="round"
      />
      <path
        d="M42.2 15.8L46.4 23.1L38.2 24.4"
        stroke="#dcfce7"
        strokeWidth="3.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Lower recycling arrow */}
      <path
        d="M46.8 31.8C47.7 40.3 41.8 48 33.4 49.4C27.5 50.4 21.7 47.8 18.4 43"
        stroke="#86efac"
        strokeWidth="3.2"
        strokeLinecap="round"
      />
      <path
        d="M21.4 49.3L17.4 42.1L25.6 40.9"
        stroke="#86efac"
        strokeWidth="3.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Smart eco-city skyline */}
      <rect x="23" y="31" width="5.2" height="10" rx="1" fill="#ffffff" />
      <rect x="29.4" y="24.5" width="6" height="16.5" rx="1" fill="#dcfce7" />
      <rect x="36.6" y="28.5" width="5" height="12.5" rx="1" fill="#ffffff" />
      <circle cx="32.4" cy="28" r="1.1" fill="#15803d" />
      <circle cx="32.4" cy="31.5" r="1.1" fill="#15803d" />
      <circle cx="32.4" cy="35" r="1.1" fill="#15803d" />
      <path d="M21 41H43" stroke="#ffffff" strokeWidth="2" strokeLinecap="round" />
    </svg>
  )
}
