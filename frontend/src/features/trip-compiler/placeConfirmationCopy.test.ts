import { test } from 'node:test';
import assert from 'node:assert/strict';
import { placeConfirmationHint } from './placeConfirmationCopy';

test('airport boundaries ask for airport or station identity', () => {
  for (const role of ['arrival', 'departure']) assert.match(placeConfirmationHint(role), /机场或车站/);
});
test('transfer endpoints ask for their own destination without implying airport identity', () => {
  assert.match(placeConfirmationHint('arrival_endpoint'), /到达后.*终点/);
  assert.match(placeConfirmationHint('departure_endpoint'), /离开前.*起点/);
  for (const role of ['arrival_endpoint', 'departure_endpoint']) assert.doesNotMatch(placeConfirmationHint(role), /机场或车站/);
});
test('ordinary places retain the unsaved identity warning', () => {
  assert.match(placeConfirmationHint('must'), /尚未作为路线地点保存/);
});
