import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { runInNewContext } from "node:vm";
import { POST } from "../../app/receive-note/route";

function receive(fields: Record<string, string>, headers: Record<string, string> = {}) {
  return POST(new Request("https://trip.example/receive-note", {
    method: "POST", body: new URLSearchParams(fields), headers,
  }));
}

test("installed app shares text through a POST inside its scope", () => {
  const manifest = JSON.parse(readFileSync("public/manifest.webmanifest", "utf8"));
  assert.equal(manifest.start_url, "/trip-compiler");
  assert.equal(manifest.scope, "/");
  assert.deepEqual(manifest.share_target, {
    action: "/receive-note", method: "POST", enctype: "application/x-www-form-urlencoded",
    params: { title: "title", text: "text", url: "url" },
  });
});

test("handoff stores plain text once, escaping script delimiters and keeping private content out of navigation", async () => {
  const text = "</script><script>alert(1)</script>\n&+";
  const response = await receive({ title: " 西安 ", text, url: "https://example.org/" }, { origin: "https://trip.example" });
  assert.equal(response.status, 200);
  assert.match(response.headers.get("cache-control")!, /no-store/);
  const html = await response.text();
  assert.ok(!html.includes(text));
  const [, nonce, script] = html.match(/<script nonce="([^"]+)">([\s\S]+?)<\/script>/)!;
  assert.ok(response.headers.get("content-security-policy")!.includes(`'nonce-${nonce}'`));
  const events: string[][] = [];
  runInNewContext(script, {
    sessionStorage: { setItem: (...args: string[]) => events.push(args) },
    location: { replace: (path: string) => events.push([path]) },
  });
  assert.deepEqual(events, [["trip:incoming-note", `西安\n${text}\nhttps://example.org/`], ["/trip-compiler?notes=1&incoming=1"]]);
  const status = { textContent: "" };
  runInNewContext(script, { document: { getElementById: () => status } });
  assert.match(status.textContent, /手动粘贴/);
});

test("deduplicates shared fields and accepts native launches", async () => {
  const response = await receive({ title: "西安", text: "西安", url: "" }, { "sec-fetch-site": "none", origin: "null" });
  assert.equal(response.status, 200);
  assert.equal((await response.text()).split("西安").length, 2);
});

test("rejects empty, invalid, excessive and cross-origin inputs", async () => {
  assert.equal((await receive({ text: " " })).status, 400);
  assert.equal((await receive({ url: "javascript:alert(1)" })).status, 400);
  assert.equal((await receive({ text: "a".repeat(12001) })).status, 413);
  assert.equal((await receive({ text: "a".repeat(140000) })).status, 413);
  assert.equal((await receive({ text: "a" }, { "content-type": "text/plain" })).status, 415);
  assert.equal((await receive({ text: "a" }, { origin: "https://other.example" })).status, 403);
  assert.equal((await receive({ text: "a" }, { "sec-fetch-site": "cross-site" })).status, 403);
});

test("honors the original host on same-origin posts behind Next", async () => {
  const headers = { host: "localhost:3028", origin: "http://localhost:3028", "sec-fetch-site": "same-origin" };
  assert.equal((await receive({ text: "西安" }, headers)).status, 200);
  assert.equal((await receive({ text: "西安" }, { ...headers, origin: "https://other.example" })).status, 403);
});
