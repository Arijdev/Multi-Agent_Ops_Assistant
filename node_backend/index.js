const express = require('express');
const bodyParser = require('body-parser');
const cors = require('cors');

const VectorStore = require('./vector_store');

const app = express();
app.use(cors());
app.use(bodyParser.json());

const store = new VectorStore();
let alerts = [];

app.post('/api/upsert', (req, res) => {
  const { id, vector, metadata } = req.body;
  if (!id || !vector) return res.status(400).json({ error: 'id and vector required' });
  store.upsert(id, vector, metadata || {});
  res.json({ status: 'ok' });
});

app.post('/api/search', (req, res) => {
  const { vector, top_k = 5 } = req.body;
  if (!vector) return res.status(400).json({ error: 'vector required' });
  const results = store.search(vector, top_k);
  res.json({ results });
});

app.post('/api/alerts', (req, res) => {
  const { alert } = req.body;
  if (!alert) return res.status(400).json({ error: 'alert required' });
  const record = { id: Date.now().toString(), ...alert };
  alerts.unshift(record);
  res.json({ status: 'ok', alert: record });
});

app.get('/api/alerts', (req, res) => {
  res.json({ alerts });
});

const PORT = process.env.PORT || 5000;
app.listen(PORT, () => console.log(`Node backend listening on ${PORT}`));
