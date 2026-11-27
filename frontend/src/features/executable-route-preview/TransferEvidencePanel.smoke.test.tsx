import React from "react";
import { test } from "node:test";
import assert from "node:assert/strict";
import { renderToStaticMarkup } from "react-dom/server";
import { TransferEvidencePanel } from "./TransferEvidencePanel";
import type { SavedTransferCheck } from "./routePreviewModel";
const check: SavedTransferCheck = {
  role: "departure", boundary: { day: 2, local_time: "18:00:00", arrive_by_time: "16:00:00", place: { canonical_name: "机场" } },
  duration_seconds: 3661, source: "amap_driving", observed_at: "2026-11-27T08:00:00+08:00",
};
test("shows saved evidence and user cutoff without live certainty", () => {
  const html = renderToStaticMarkup(<TransferEvidencePanel checks={[check]} day={2} />);
  for (const text of ["机场", "最晚到达截止", "16:00", "62 分钟", check.observed_at, "当前交通未复核", "北京时间", "2026/11/27 08:00"]) assert.ok(html.includes(text));
});
test("arrival does not imply a missing departure deadline", () => {
  const html = renderToStaticMarkup(<TransferEvidencePanel checks={[{ ...check, role: "arrival", boundary: { ...check.boundary, arrive_by_time: null }, observed_at: "invalid" }]} day={2} />);
  assert.ok(html.includes("抵达时间"));
  assert.ok(html.includes("观测时间待核验"));
  assert.ok(!html.includes("未提供最晚到达时间"));
  assert.ok(!html.includes('datetime="invalid"'));
});
test("legacy and other-day records do not show a panel", () => {
  assert.equal(renderToStaticMarkup(<TransferEvidencePanel day={2} />), "");
  assert.equal(renderToStaticMarkup(<TransferEvidencePanel checks={[check]} day={1} />), "");
});
test("missing cutoff and invalid duration remain unknown", () => {
  const html = renderToStaticMarkup(<TransferEvidencePanel checks={[{ ...check, duration_seconds: NaN, boundary: { ...check.boundary, arrive_by_time: null } }]} day={2} />);
  assert.ok(html.includes("未提供最晚到达时间"));
  assert.ok(html.includes("时长待核验"));
});
