class VectorStore {
  constructor() {
    this.items = {}; // id -> { vector: [], metadata: {} }
  }

  upsert(id, vector, metadata = {}) {
    this.items[id] = { vector, metadata };
  }

  _dot(a, b) {
    return a.reduce((s, v, i) => s + v * b[i], 0);
  }

  _norm(a) {
    return Math.sqrt(a.reduce((s, v) => s + v * v, 0));
  }

  _cosine(a, b) {
    const denom = this._norm(a) * this._norm(b);
    if (!denom) return 0;
    return this._dot(a, b) / denom;
  }

  search(queryVector, top_k = 5) {
    const scores = Object.entries(this.items).map(([id, val]) => ({
      id,
      score: this._cosine(queryVector, val.vector),
      metadata: val.metadata,
    }));
    scores.sort((a, b) => b.score - a.score);
    return scores.slice(0, top_k);
  }
}

module.exports = VectorStore;
