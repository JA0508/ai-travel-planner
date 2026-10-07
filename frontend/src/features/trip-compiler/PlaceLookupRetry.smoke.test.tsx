import assert from "node:assert/strict";
import test from "node:test";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { PlaceLookupRetry } from "./PlaceLookupRetry";

test("missing candidates preserve the mention and offer an in-place lookup", () => {
  const html = renderToStaticMarkup(<PlaceLookupRetry tripId="trip" identityId="place" name="李子坝轻轨站" busy={false} onConfirm={() => undefined} />);
  assert.match(html, /重新查找/);
  assert.match(html, /李子坝轻轨站/);
  assert.match(html, /已保留/);
  assert.doesNotMatch(html, /返回补充更具体的名称/);
});
