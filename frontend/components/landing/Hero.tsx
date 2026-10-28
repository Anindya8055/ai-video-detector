"use client";

import { motion } from "framer-motion";
import UploadZone from "@/components/UploadZone";

export default function Hero() {
  return (
    <section className="relative overflow-hidden px-6 pt-28 pb-20">
      <div className="absolute inset-0 -z-10 bg-gradient-radial from-accent/10 via-transparent to-transparent" />
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="text-center max-w-3xl mx-auto"
      >
        <span className="inline-block text-xs font-medium tracking-wide uppercase text-accent bg-accent/10 rounded-full px-3 py-1 mb-6">
          Multi-signal AI detection engine
        </span>
        <h1 className="text-5xl sm:text-6xl font-bold tracking-tight mb-6">
          AI Video <span className="gradient-text">Detector</span>
        </h1>
        <p className="text-lg text-foreground/60 mb-12">
          Detect AI-generated videos, deepfakes, and manipulated media in seconds.
        </p>
      </motion.div>

      <motion.div
        initial={{ opacity: 0, y: 30 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6, delay: 0.2 }}
      >
        <UploadZone />
      </motion.div>
    </section>
  );
}
