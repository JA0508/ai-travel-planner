import assert from "node:assert/strict";
import test from "node:test";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { PlaceAtlas, projectPlaces } from "./PlaceAtlas";

const place = {
  stable_id: "a", original_name: "老街", canonical_name: "滨江老街",
  resolution_status: "verified", latitude: 0, longitude: 0, anchor: "place-a",
};

test("only verified finite coordinates are mapped, with separate missing and pending counts", () => {
  const html = renderToStaticMarkup(<PlaceAtlas places={[
    place,
    { ...place, resolution_status: "ambiguous", canonical_name: "未定" },
    { ...place, resolution_status: "unresolved" },
    ...[null, undefined, NaN, Infinity, 91].map(latitude => ({ ...place, latitude })),
    { ...place, longitude: -181 },
  ]} />);
  assert.match(html, /滨江老街/);
  assert.match(html, /href="#place-a"/);
  assert.match(html, /2 处待确认/);
  assert.match(html, /6 处缺少有效坐标/);
  assert.doesNotMatch(html, /未定|NaN|Infinity|<polyline/);
  assert.deepEqual(projectPlaces([place]).map(({ x, y }) => [x, y]), [[160, 90]]);
});

test("north is up and east is right, with duplicate locations still reachable by name", () => {
  const second = { ...place, latitude: 1, longitude: 1, stable_id: "b", anchor: "#b", canonical_name: null };
  const third = { ...second, stable_id: "c", anchor: "c" };
  const [a, b, c] = projectPlaces([place, second, third]);
  assert.ok(a.x < b.x && a.y > b.y);
  assert.deepEqual([b.x, b.y], [c.x, c.y]);
  const html = renderToStaticMarkup(<PlaceAtlas places={[place, second, third]} />);
  assert.match(html, /href="#b"/);
  assert.match(html, /href="#c"/);
  assert.match(html, />老街</);
});

test("no artificial map when no verified location is available", () => {
  assert.equal(renderToStaticMarkup(<PlaceAtlas places={[]} />), "");
  const html = renderToStaticMarkup(<PlaceAtlas places={[{ ...place, longitude: null }]} />);
  assert.doesNotMatch(html, /<svg/);
  assert.match(html, /1 处缺少有效坐标/);
});
