"use client";

import { motion } from "framer-motion";

interface Props {
  value: number; // 0-1
  label: string;
  colorClass?: string;
  size?: number;
}

export default function ConfidenceRing({ value, label, colorClass = "text-accent", size = 160 }: Props) {
  const radius = size / 2 - 12;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - value);

  return (
    <div className="flex flex-col items-center gap-2">
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90 absolute inset-0">
          <circle cx={size / 2} cy={size / 2} r={radius} strokeWidth={12} className="stroke-foreground/10" fill="none" />
          <motion.circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            strokeWidth={12}
            fill="none"
            strokeLinecap="round"
            className={colorClass}
            stroke="currentColor"
            strokeDasharray={circumference}
            initial={{ strokeDashoffset: circumference }}
            animate={{ strokeDashoffset: offset }}
            transition={{ duration: 1.2, ease: "easeOut" }}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <div className="text-3xl font-bold">{Math.round(value * 100)}%</div>
        </div>
      </div>
      <div className="text-xs text-foreground/50">{label}</div>
    </div>
  );
}
