import {BluebirdCache} from './web/cache.mjs'
import assert from 'node:assert/strict'
const cache = new BluebirdCache()
let count = 0, release
const gate = new Promise(resolve => { release = resolve })
const load = async key => { count++; await gate; return key }
const pending = [cache.getOrLoad('x', load), cache.getOrLoad('x', load)]
for (const value of [false, undefined, null, 0]) {
  assert.equal(await cache.getOrLoad(value, () => value), value)
  assert.equal(await cache.getOrLoad(value, () => 'bad'), value)
}
release()
assert.deepEqual(await Promise.all(pending), ['x','x'])
assert.equal(count,1)
for (const fn of [() => {throw Error('fail')}, async () => {throw Error('fail')}]) {
  await assert.rejects(cache.getOrLoad(fn, fn), /fail/)
  assert.equal(await cache.getOrLoad(fn, () => 42),42)
}
