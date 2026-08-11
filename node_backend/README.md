Node Backend (Vector Retrieval)

This minimal Node.js service provides a simple in-memory vector store and endpoints for upsert/search and alert ingestion. It's intended as a local prototype; replace the vector store with Pinecone/Weaviate/Chroma for production.

Run

```bash
cd node_backend
npm install
npm start
```

Endpoints

- `POST /api/upsert` { id, vector: number[], metadata }
- `POST /api/search` { vector: number[], top_k }
- `POST /api/alerts` { alert: { title, summary, source }}
- `GET /api/alerts` returns stored alerts
