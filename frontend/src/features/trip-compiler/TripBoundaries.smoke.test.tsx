import assert from "node:assert/strict";
import test from "node:test";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { TripBoundaries } from "./TripBoundaries";
import type { FormalTripIntentContract } from "../intent-confirmation/intentTypes";

test("relative departure keeps departure and arrive-by clocks distinct", () => {
  const html = renderToStaticMarkup(<TripBoundaries contract={{ departure_boundary: {
    metadata: {} as never, boundary_type: "departure", local_datetime: null, day: 3, local_time: "16:30", arrive_by_time: "14:30", timezone: "Asia/Shanghai", flexibility_minutes: 0, location_candidate_id: null, location_text: "江北机场",
  } }} />);
  assert.match(html, /第 3 天 16:30/);
  assert.match(html, /14:30 前到达/);
  assert.match(html, /不代表机场接驳或交通班次已核验/);
});

test("relative windows show day and only the known side of the limit", () => {
  const html = renderToStaticMarkup(<TripBoundaries contract={{ availability_windows: [
    { metadata: {} as never, date: null, day: 1, start_time: "20:30", end_time: null, timezone: "Asia/Shanghai", crosses_midnight: false },
    { metadata: {} as never, date: null, day: 3, start_time: null, end_time: "14:30", timezone: "Asia/Shanghai", crosses_midnight: false },
  ] }} />);
  assert.match(html, /第 1 天/);
  assert.match(html, /20:30 起/);
  assert.match(html, /第 3 天/);
  assert.match(html, /14:30 前/);
  assert.doesNotMatch(html, /00:00/);
});

test("missing boundaries remain unknown rather than free time", () => {
  const html = renderToStaticMarkup(<TripBoundaries contract={{}} />);
  assert.match(html, /这趟旅行的边界/);
  assert.match(html, /尚未识别/);
  assert.doesNotMatch(html, /自由安排|路线已满足/);
});

test("shows server-local boundary times without timezone conversion or enforcement claim", () => {
  const boundary: FormalTripIntentContract["arrival_boundary"] = {
    boundary_type: "arrival", local_datetime: "2026-11-01T20:30:00", timezone: "Asia/Shanghai",
    flexibility_minutes: 0, location_candidate_id: null, location_text: "江北机场",
    metadata: { field_id: "arrival", field_path: "arrival", kind: "hard", confirmation_state: "proposed", authority: "direct_user_proposal", confidence: null, source_refs: [], compiler_rule_code: "test", warning_codes: [] },
  };
  const html = renderToStaticMarkup(<TripBoundaries contract={{ arrival_boundary: boundary, departure_boundary: { ...boundary, boundary_type: "departure", local_datetime: "2026-11-03T14:30:00" } }} />);
  assert.match(html, /2026-11-01 20:30/);
  assert.match(html, /2026-11-03 14:30/);
  assert.match(html, /江北机场/);
  assert.match(html, /不代表机场接驳或交通班次已核验/);
  assert.doesNotMatch(html, /路线已满足/);
  const partial = renderToStaticMarkup(<TripBoundaries contract={{
    arrival_boundary: { ...boundary, location_text: null, timezone: "unknown" },
    availability_windows: [
      { metadata: boundary.metadata, date: "2026-11-02", start_time: "10:00", end_time: "18:00", timezone: "Asia/Shanghai", crosses_midnight: false },
      { metadata: boundary.metadata, date: "2026-11-03", start_time: "22:00", end_time: "01:00", timezone: "Asia/Shanghai", crosses_midnight: true },
    ],
  }} />);
  assert.match(partial, /地点尚未识别/);
  assert.match(partial, /时区待确认/);
  assert.match(partial, /10:00/);
  assert.match(partial, /跨午夜/);
});

test("secondary windows are collapsed without hiding the uncertainty warning", () => {
  const html = renderToStaticMarkup(<TripBoundaries contract={{ availability_windows: [
    { metadata: {} as never, date: null, day: 1, start_time: "20:30", end_time: null, timezone: "Asia/Shanghai", crosses_midnight: false },
  ] }} />);
  assert.match(html, /<details class="tc-boundary-windows"><summary>已识别的可用时段/);
  assert.doesNotMatch(html, /<details[^>]*\bopen/);
  assert.match(html, /<\/details><p class="tc-boundary-warning">/);
});
