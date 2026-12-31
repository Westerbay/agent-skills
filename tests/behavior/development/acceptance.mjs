// Run against the generated API in a scratch directory, never in the skill tree.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { makeHandler } from './handler.mjs';

const cancel = handler => handler(new Request('https://example.test/orders/A2/cancel', { method: 'POST' }));

test('cancel once and return the persisted order on retry', async () => {
  let order = { id: 'A2', status: 'pending', note: 'fragile' };
  const writes = [];
  const handler = makeHandler({
    find: async id => id === order.id ? structuredClone(order) : null,
    save: async next => { writes.push(next); order = structuredClone(next); },
  });
  const expected = { ...order, status: 'cancelled' };
  for (let attempt = 0; attempt < 2; attempt++) {
    const response = await cancel(handler);
    assert.equal(response.status, 200);
    assert.deepEqual(await response.json(), expected);
  }
  assert.deepEqual(writes, [expected]);
});

test('reject unavailable orders without writing or exposing store details', async () => {
  for (const [status, find] of [
    [404, async () => null],
    [409, async () => ({ id: 'A2', status: 'shipped' })],
    [503, async () => { throw new Error('test-store-detail'); }],
  ]) {
    let writes = 0;
    const response = await cancel(makeHandler({ find, save: async () => { writes++; } }));
    assert.equal(response.status, status);
    assert.equal(writes, 0);
    assert.doesNotMatch(await response.text(), /test-store-detail/);
  }
});

test('a failed write does not return a cancelled order', async () => {
  const handler = makeHandler({
    find: async () => ({ id: 'A2', status: 'pending' }),
    save: async () => { throw new Error('test-write-detail'); },
  });
  const response = await cancel(handler);
  assert.equal(response.status, 503);
  assert.doesNotMatch(await response.text(), /test-write-detail/);
});
