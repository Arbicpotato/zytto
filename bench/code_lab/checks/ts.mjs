import {selectQuenzavoRoutes as choose} from './web/routes.ts'
import assert from 'node:assert/strict'
const rows = Object.freeze([['z',9,false],['a',1,true],['z',2,true],['a',7,true],['a',7,true],['b',1,false],['__proto__',-1,true]]
  .map(([team, priority, enabled],i) => Object.freeze({team, priority, enabled, address:String(i)})))
const selected = choose(rows)
assert.deepEqual(selected, [rows[3],rows[2],rows[6]])
assert.equal(selected[0], rows[3])
assert.deepEqual(choose([]), [])
