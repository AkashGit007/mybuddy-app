import { afterEach, expect, test, vi } from "vitest";
import { getBrief, request } from "./api";

const reply = (status: number, body: unknown) => {
  const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify(body), { status }));
  vi.stubGlobal("fetch", fetch);
  return fetch;
};
afterEach(() => vi.unstubAllGlobals());

test("sends the token", async () => {
  const fetch = reply(200, {});
  await request("/x", { token: "abc" });
  expect(fetch.mock.calls[0][1].headers.Authorization).toBe("Bearer abc");
});

test("turns validation errors into a readable message", async () => {
  reply(422, { detail: [{ msg: "Value error, Bad age" }] });
  await expect(request("/x")).rejects.toThrow("Bad age");
});

test("a missing brief is null", async () => {
  reply(404, { detail: "No brief" });
  await expect(getBrief("t", "w", "b")).resolves.toBeNull();
});

test("explains an unreachable server", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("down")));
  await expect(request("/x")).rejects.toThrow("Cannot reach the server");
});
