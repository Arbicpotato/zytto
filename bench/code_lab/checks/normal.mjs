import {applyDiscount as price} from './web/tax.mjs'
import assert from 'node:assert/strict'
for (const n of [0,1,5,50,1003,Number.MAX_SAFE_INTEGER-1,Number.MAX_SAFE_INTEGER]) {
  for (let p=0; p<=100; p++)
    assert.equal(price(n,p),Number((BigInt(n)*BigInt(100-p)+50n)/100n))
}
for (const args of [[-1,1],[1,-1],[1,101],[1,0.5],[1.1,2],[Infinity,0],[2**53,1]])
  assert.throws(() => price(...args),RangeError)
