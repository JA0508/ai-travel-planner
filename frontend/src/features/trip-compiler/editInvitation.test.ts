import test from "node:test";
import assert from "node:assert/strict";
import { editUrl, readInvitation } from "./editInvitation";

test("invitation is fragment-only and does not carry draft/recovery parameters", () => {
  const token = "a-_" + "0".repeat(40);
  const url = new URL(editUrl("https://travel.example", "a&b", token));
  assert.equal(url.search, "?trip=a%26b");
  assert.equal(readInvitation(url.hash), token);
  for (const part of ["", "#edit=short", "#edit=" + token + "&extra", "#edit=" + token + "\n"]) {
    assert.equal(readInvitation(part), null);
  }
});
