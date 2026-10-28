import { describe, expect, it } from "vitest";
import { cn, formatDuration, formatPct } from "./utils";

describe("formatPct", () => {
  it("converts a 0-1 ratio to a rounded percentage string", () => {
    expect(formatPct(0.5)).toBe("50%");
    expect(formatPct(0.923)).toBe("92%");
    expect(formatPct(0)).toBe("0%");
    expect(formatPct(1)).toBe("100%");
  });
});

describe("formatDuration", () => {
  it("formats seconds as m:ss", () => {
    expect(formatDuration(0)).toBe("0:00");
    expect(formatDuration(65)).toBe("1:05");
    expect(formatDuration(3599)).toBe("59:59");
  });

  it("rounds fractional seconds", () => {
    expect(formatDuration(90.6)).toBe("1:31");
  });
});

describe("cn", () => {
  it("merges class names and resolves tailwind conflicts", () => {
    expect(cn("p-2", "p-4")).toBe("p-4");
    expect(cn("text-sm", undefined, "font-bold")).toBe("text-sm font-bold");
  });
});
