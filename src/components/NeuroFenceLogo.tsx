import React from 'react';

interface LogoProps {
  className?: string;
}

/**
 * Custom NeuroFence emblem combining a precision geometric shield and neural circuit nodes
 * calibrated for the Warm Ivory & Cobalt scientific laboratory palette.
 */
export const NeuroFenceLogo: React.FC<LogoProps> = ({ className = 'w-8 h-8' }) => (
  <svg
    viewBox="0 0 40 40"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={className}
    aria-hidden="true"
  >
    <path
      d="M20 3.5L6.5 9V19.2C6.5 27.8 12.25 35.4 20 37.5C27.75 35.4 33.5 27.8 33.5 19.2V9L20 3.5Z"
      fill="#FFFFFF"
      stroke="#202B39"
      strokeWidth="1.6"
      strokeLinejoin="round"
    />
    <path
      d="M13 15.5L20 12L27 15.5M13 15.5L20 21M27 15.5L20 21M13 15.5L14.5 24.5L20 28.5M27 15.5L25.5 24.5L20 28.5M20 21V28.5"
      stroke="#738091"
      strokeWidth="1.25"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    <circle cx="20" cy="12" r="2.1" fill="#3457D5" />
    <circle cx="13" cy="15.5" r="1.9" fill="#3457D5" />
    <circle cx="27" cy="15.5" r="1.9" fill="#3457D5" />
    <circle cx="20" cy="21" r="2.4" fill="#FFFFFF" stroke="#3457D5" strokeWidth="1.4" />
    <circle cx="14.5" cy="24.5" r="1.8" fill="#78A994" />
    <circle cx="25.5" cy="24.5" r="1.8" fill="#78A994" />
    <circle cx="20" cy="28.5" r="2.0" fill="#202B39" />
  </svg>
);
