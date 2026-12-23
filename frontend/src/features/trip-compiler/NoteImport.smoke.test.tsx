import assert from "node:assert/strict";
import test from "node:test";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { NoteImport } from "./NoteImport";

test("compact importer starts collapsed and cannot submit the surrounding form", () => {
  const html = renderToStaticMarkup(<NoteImport disabled onInsert={() => {}} />);
  assert.match(html, /小红书笔记导入/);
  assert.match(html, /aria-expanded="false"/);
  assert.match(html, /type="button" disabled=""/);
  assert.doesNotMatch(html, /<textarea/);
});
