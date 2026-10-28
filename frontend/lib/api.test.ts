import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, getHistory, getStatus } from "./api";

describe("getStatus", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("returns the parsed job record on success", async () => {
    const fakeJob = { job_id: "abc", status: "done" };
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => fakeJob,
      })
    );

    const result = await getStatus("abc");
    expect(result).toEqual(fakeJob);
  });

  it("throws ApiError with the server-provided detail on failure", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 404,
        json: async () => ({ detail: "Job not found" }),
      })
    );

    await expect(getStatus("missing")).rejects.toMatchObject({
      message: "Job not found",
      status: 404,
    });
    await expect(getStatus("missing")).rejects.toBeInstanceOf(ApiError);
  });
});

describe("getHistory", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("returns a list of job records", async () => {
    const jobs = [{ job_id: "1" }, { job_id: "2" }];
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({ ok: true, json: async () => jobs })
    );
    expect(await getHistory()).toEqual(jobs);
  });
});
