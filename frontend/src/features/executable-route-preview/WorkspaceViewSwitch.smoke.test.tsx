import React from 'react';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { renderToStaticMarkup } from 'react-dom/server';
import { WorkspaceViewSwitch } from './WorkspaceViewSwitch';
test('view switch exposes the selected working surface without navigation', () => {
  for (const view of ['schedule', 'map'] as const) {
    const html = renderToStaticMarkup(<WorkspaceViewSwitch view={view} onChange={() => {}} />);
    assert.match(html, /切换工作区视图/);
    assert.equal((html.match(/aria-pressed="true"/g) ?? []).length, 1);
    assert.match(html, /日程/); assert.match(html, /地图与地点/);
  }
});
