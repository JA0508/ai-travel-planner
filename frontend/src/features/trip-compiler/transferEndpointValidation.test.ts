import { test } from 'node:test';
import assert from 'node:assert/strict';
import { transferEndpointError } from './transferEndpointValidation';
test('blank or whitespace place gets an actionable error', () => {
  for (const name of ['', '   ', '\n']) assert.match(transferEndpointError(name, '22:30')!, /地点/);
});
test('invalid clocks are rejected before submission', () => {
  for (const time of ['', '24:00', '12:60', '9:30']) assert.match(transferEndpointError('解放碑', time)!, /时间/);
});
test('valid endpoints include midnight and last minute', () => {
  for (const time of ['00:00', '22:30', '23:59']) assert.equal(transferEndpointError(' 解放碑 ', time), null);
});
