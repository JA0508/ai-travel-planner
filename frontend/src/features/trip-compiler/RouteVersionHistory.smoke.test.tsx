import assert from "node:assert/strict";
import test from "node:test";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { RouteVersionHistory } from "./RouteVersionHistory";

test("history starts collapsed without claiming any snapshot is current", () => {
  const html = renderToStaticMarkup(<RouteVersionHistory tripId="fixture" currentRevisionId="r1" />);
  assert.match(html, /版本记录/);
  assert.match(html, /aria-expanded="false"/);
  assert.doesNotMatch(html, /恢复为新版本|当时路线（只读）/);
});
