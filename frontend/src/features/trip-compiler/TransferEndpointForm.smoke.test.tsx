import assert from "node:assert/strict";
import test from "node:test";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { TransferEndpointForm } from "./TransferEndpointForm";

const props = { tripId: "trip-fixture", revisionId: "revision-fixture", draftVersion: 2 };

test("arrival endpoint form restores saved inputs and states latest-arrival semantics", () => {
  const html = renderToStaticMarkup(<TransferEndpointForm {...props} role="arrival" savedQuery="测试酒店" savedTime="20:30:00" />);
  assert.match(html, /到达后接驳终点（非景点）/);
  assert.match(html, /最晚到达接驳终点时间（当地时间）/);
  assert.match(html, /value="测试酒店"/);
  assert.match(html, /value="20:30"/);
  assert.match(html, /maxLength="160"/);
  assert.doesNotMatch(html, /disabled=""/);
});

test("departure endpoint form states earliest-ready semantics and disables edits and save", () => {
  const html = renderToStaticMarkup(<TransferEndpointForm {...props} role="departure" disabled />);
  assert.match(html, /离开前接驳起点（非景点）/);
  assert.match(html, /最早可从接驳起点出发时间（当地时间）/);
  assert.match(html, /<fieldset disabled="">/);
  assert.match(html, /<button type="submit" disabled="">/);
});
