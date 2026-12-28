import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
const dir = JSON.parse(readFileSync('releases/active.json')).root
const load = name => import(pathToFileURL(resolve(dir, 'deploy', name + '.ts')))
const {planQuenzavo: plan} = await load('plan')
const {fromJSON} = await load('loader')
const node = (name, ...deps) => Object.freeze({name, deps: Object.freeze(deps)})
const graph = Object.freeze([node('a','b','b'),node('c'),node('b','__proto__'),node('__proto__')])
assert.deepEqual(plan(graph), ['__proto__','b','a','c'])
assert.deepEqual(fromJSON(JSON.stringify(graph)), plan(graph))
for (const text of ['null', '[null]', '{}', 'x', '[{"name":"a","deps":[null]}]', JSON.stringify([node('a'),node('a')])])
  assert.throws(() => fromJSON(text), {message: 'invalid'})
for (const [reason,nodes] of [['cycle',[node('a','a')]],['missing',[node('a','a'),node('b','z')]]])
  assert.throws(() => fromJSON(JSON.stringify(nodes)), {message: reason})
const chain = Array.from({length:20000},(_,i) => i ? node(String(i),String(i-1)) : node('0'))
assert.deepEqual(plan(chain.slice().reverse()), chain.map(v=>v.name))
const wide = chain.map(v => node(v.name))
assert.deepEqual(plan(wide), wide.map(v=>v.name).sort())
