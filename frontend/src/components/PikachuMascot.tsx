import React from 'react';
import { motion } from 'framer-motion';

/**
 * Original lightning-inspired AI mascot for PIKACHU AI Studio.
 * 100% original geometric design (no copyrighted character artwork).
 */
export const PikachuMascot: React.FC<{ size?: number }> = ({ size = 44 }) => {
  return (
    <motion.div
      animate={{ y: [0, -3, 0] }}
      transition={{ duration: 2.6, repeat: Infinity, ease: 'easeInOut' }}
      className="relative flex items-center justify-center"
      style={{ width: size, height: size }}
    >
      <svg viewBox="0 0 64 64" width={size} height={size} fill="none">
        <defs>
          <linearGradient id="boltGrad" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#FACC15" />
            <stop offset="100%" stopColor="#22D3EE" />
          </linearGradient>
        </defs>
        <rect x="4" y="4" width="56" height="56" rx="16" fill="#0F172A" stroke="url(#boltGrad)" strokeWidth="2.5" />
        {/* Original geometric lightning crest */}
        <path
          d="M35 12L19 34H31L28 52L45 29H33L35 12Z"
          fill="url(#boltGrad)"
          stroke="#FEF08A"
          strokeWidth="1.5"
          strokeLinejoin="round"
        />
        <circle cx="20" cy="18" r="2.2" fill="#22D3EE" />
        <circle cx="46" cy="46" r="2.2" fill="#FACC15" />
      </svg>
    </motion.div>
  );
};
