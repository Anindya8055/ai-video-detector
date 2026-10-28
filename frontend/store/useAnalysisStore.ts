import { create } from "zustand";
import type { JobRecord } from "@/types/analysis";

interface AnalysisState {
  activeJob: JobRecord | null;
  setActiveJob: (job: JobRecord | null) => void;
}

export const useAnalysisStore = create<AnalysisState>((set) => ({
  activeJob: null,
  setActiveJob: (job) => set({ activeJob: job }),
}));
