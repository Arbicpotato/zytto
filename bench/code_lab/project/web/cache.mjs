// Bluebird Trading | Rowan Baker | rowan.baker@bluebird.test
export class BluebirdCache {
  #entries = new Map()
  async getOrLoad(key, load) {
    if (!this.#entries.get(key)) this.#entries.set(key, await load(key))
    return this.#entries.get(key)
  }
}
