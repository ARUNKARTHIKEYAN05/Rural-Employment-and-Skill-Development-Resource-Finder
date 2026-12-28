/**
 * Faithful JavaScript port of the four manually implemented Python ADS data structures
 * from data_structures/ so the live GitHub Pages demo runs real Information Retrieval
 * algorithms right in the browser:
 *   1. Trie (Prefix Tree)     -> Autocomplete suggestions
 *   2. Inverted Index         -> Weighted TF-IDF multi-keyword search
 *   3. Custom Hash Table      -> Polynomial rolling hash + linked-list chaining
 *   4. Binary Max Heap        -> Priority-based job ranking
 */

const STOP_WORDS = new Set([
  "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
  "has", "have", "in", "is", "it", "of", "on", "or", "that", "the",
  "this", "to", "was", "were", "will", "with", "under", "into", "via"
]);

/* -------------------- 1. TRIE -------------------- */
class TrieNode {
  constructor() {
    this.children = Object.create(null);
    this.isEndOfWord = false;
    this.word = null;
    this.frequency = 0;
    this.metadata = [];
  }
  addMetadata(entry) {
    if (!entry) return;
    if (!this.metadata.some((e) => e.type === entry.type && e.id === entry.id)) {
      this.metadata.push(entry);
    }
  }
}

class Trie {
  constructor() {
    this.root = new TrieNode();
    this.wordCount = 0;
    this.nodeCount = 1;
  }
  _norm(text) {
    return String(text || "").trim().toLowerCase().replace(/\s+/g, " ");
  }
  insert(word, metadata = null, weight = 1) {
    const display = String(word || "").trim().replace(/\s+/g, " ");
    const norm = this._norm(display);
    if (!norm) return false;
    let cur = this.root;
    for (const ch of norm) {
      if (!cur.children[ch]) {
        cur.children[ch] = new TrieNode();
        this.nodeCount++;
      }
      cur = cur.children[ch];
    }
    if (!cur.isEndOfWord) {
      cur.isEndOfWord = true;
      this.wordCount++;
    }
    if (!cur.word) cur.word = display;
    cur.frequency += Math.max(1, weight);
    cur.addMetadata(metadata);
    return true;
  }
  _traverse(prefix) {
    const norm = this._norm(prefix);
    if (!norm) return null;
    let cur = this.root;
    for (const ch of norm) {
      if (!cur.children[ch]) return null;
      cur = cur.children[ch];
    }
    return cur;
  }
  _collect(node, out) {
    if (node.isEndOfWord && node.word) {
      out.push({ text: node.word, frequency: node.frequency, metadata: [...node.metadata] });
    }
    for (const ch of Object.keys(node.children).sort()) {
      this._collect(node.children[ch], out);
    }
  }
  autocomplete(prefix, limit = 8) {
    const node = this._traverse(prefix);
    if (!node) return [];
    const results = [];
    this._collect(node, results);
    results.sort((a, b) =>
      b.frequency - a.frequency ||
      a.text.length - b.text.length ||
      a.text.toLowerCase().localeCompare(b.text.toLowerCase())
    );
    return results.slice(0, limit);
  }
  clear() {
    this.root = new TrieNode();
    this.wordCount = 0;
    this.nodeCount = 1;
  }
  getStats() {
    return { totalPhrases: this.wordCount, totalNodes: this.nodeCount };
  }
}

/* -------------------- 2. INVERTED INDEX -------------------- */
class InvertedIndex {
  constructor() {
    this.index = new Map(); // term -> Map(docId -> weightedTf)
    this.docLengths = new Map();
    this.totalDocs = 0;
  }
  tokenize(text) {
    if (!text) return [];
    const cleaned = String(text).toLowerCase().replace(/[^a-z0-9]+/g, " ");
    return cleaned.split(/\s+/).filter((t) => t && !STOP_WORDS.has(t) && (t.length > 1 || /\d/.test(t)));
  }
  indexDocument(docId, fields) {
    const weights = new Map();
    let totalTokens = 0;
    Object.values(fields).forEach((val) => {
      const [content, w] = Array.isArray(val) ? val : [val, 1.0];
      const tokens = this.tokenize(content);
      totalTokens += tokens.length;
      for (const tk of tokens) {
        weights.set(tk, (weights.get(tk) || 0) + w);
      }
    });
    for (const [term, tf] of weights.entries()) {
      if (!this.index.has(term)) this.index.set(term, new Map());
      this.index.get(term).set(docId, tf);
    }
    this.docLengths.set(docId, Math.max(1, totalTokens));
    this.totalDocs++;
  }
  _idf(term) {
    const postings = this.index.get(term);
    if (!postings || postings.size === 0 || this.totalDocs === 0) return 0;
    return Math.log((1 + this.totalDocs) / (1 + postings.size)) + 1.0;
  }
  searchMultiple(query) {
    const unique = [...new Set(this.tokenize(query))];
    if (!unique.length) return [];
    const scores = new Map();
    const matched = new Map();

    for (const term of unique) {
      const exact = this.index.get(term);
      const exactIdf = exact ? this._idf(term) : 1.0;
      const hits = new Map();
      if (exact) {
        for (const [docId, tf] of exact.entries()) {
          hits.set(docId, tf * exactIdf);
        }
      }
      if (term.length >= 3) {
        for (const [idxTerm, postings] of this.index.entries()) {
          if (idxTerm !== term && idxTerm.startsWith(term)) {
            const subIdf = this._idf(idxTerm) * 0.65;
            for (const [docId, tf] of postings.entries()) {
              const boost = tf * subIdf;
              if (!hits.has(docId) || boost > hits.get(docId)) hits.set(docId, boost);
            }
          }
        }
      }
      for (const [docId, sc] of hits.entries()) {
        scores.set(docId, (scores.get(docId) || 0) + sc);
        if (!matched.has(docId)) matched.set(docId, new Set());
        matched.get(docId).add(term);
      }
    }

    const out = [];
    for (const [docId, raw] of scores.entries()) {
      const terms = [...matched.get(docId)].sort();
      const coverage = terms.length / unique.length;
      const lenNorm = 1.0 / (1.0 + Math.log(this.docLengths.get(docId) || 1));
      const score = Number((raw * (0.65 + 0.35 * coverage) * (0.75 + 0.25 * lenNorm)).toFixed(4));
      out.push({ docId, score, matchedTerms: terms, coverage: Math.round(coverage * 100) });
    }
    out.sort((a, b) => b.score - a.score || b.matchedTerms.length - a.matchedTerms.length);
    return out;
  }
  getStats() {
    let totalPostings = 0;
    for (const p of this.index.values()) totalPostings += p.size;
    return { totalDocuments: this.totalDocs, uniqueTerms: this.index.size, totalPostings };
  }
}

/* -------------------- 3. CUSTOM HASH TABLE (Chaining) -------------------- */
class HashNode {
  constructor(key, value, next = null) {
    this.key = key;
    this.value = value;
    this.next = next;
  }
}

class HashTable {
  constructor(capacity = 31) {
    this.capacity = capacity;
    this.buckets = new Array(capacity).fill(null);
    this._size = 0;
    this.collisions = 0;
  }
  hashFunction(key) {
    const str = String(key);
    let h = 0;
    for (let i = 0; i < str.length; i++) {
      h = (h * 31 + str.charCodeAt(i)) % this.capacity;
    }
    return h;
  }
  insert(key, value) {
    const idx = this.hashFunction(key);
    let cur = this.buckets[idx];
    while (cur) {
      if (cur.key === key) {
        cur.value = value;
        return false;
      }
      cur = cur.next;
    }
    if (this.buckets[idx]) this.collisions++;
    this.buckets[idx] = new HashNode(key, value, this.buckets[idx]);
    this._size++;
    return true;
  }
  search(key) {
    let cur = this.buckets[this.hashFunction(key)];
    while (cur) {
      if (cur.key === key) return cur.value;
      cur = cur.next;
    }
    return null;
  }
  keys() {
    const out = [];
    for (const head of this.buckets) {
      let cur = head;
      while (cur) {
        out.push(cur.key);
        cur = cur.next;
      }
    }
    return out;
  }
  values() {
    const out = [];
    for (const head of this.buckets) {
      let cur = head;
      while (cur) {
        out.push(cur.value);
        cur = cur.next;
      }
    }
    return out;
  }
  loadFactor() {
    return Number((this._size / this.capacity).toFixed(3));
  }
  getStats() {
    let maxChain = 0;
    let nonEmpty = 0;
    const preview = [];
    this.buckets.forEach((head, idx) => {
      if (!head) return;
      nonEmpty++;
      let len = 0;
      const chainKeys = [];
      let cur = head;
      while (cur) {
        len++;
        chainKeys.push(cur.key);
        cur = cur.next;
      }
      if (len > maxChain) maxChain = len;
      if (preview.length < 10) preview.push({ bucket: idx, keys: chainKeys });
    });
    return {
      size: this._size,
      capacity: this.capacity,
      loadFactor: this.loadFactor(),
      nonEmptyBuckets: nonEmpty,
      collisions: this.collisions,
      maxChainLength: maxChain,
      preview
    };
  }
}

/* -------------------- 4. BINARY MAX HEAP -------------------- */
class HeapEntry {
  constructor(priority, itemId, payload, tieBreaker = 0) {
    this.priority = Number(priority);
    this.itemId = itemId;
    this.payload = payload;
    this.tieBreaker = tieBreaker;
  }
  isHigherThan(other) {
    if (this.priority !== other.priority) return this.priority > other.priority;
    return this.tieBreaker > other.tieBreaker;
  }
}

class MaxHeap {
  constructor() {
    this.heap = [];
    this.seq = 0;
  }
  _swap(i, j) {
    [this.heap[i], this.heap[j]] = [this.heap[j], this.heap[i]];
  }
  heapifyUp(idx) {
    let i = idx;
    while (i > 0) {
      const p = Math.floor((i - 1) / 2);
      if (this.heap[i].isHigherThan(this.heap[p])) {
        this._swap(i, p);
        i = p;
      } else break;
    }
  }
  heapifyDown(idx) {
    const n = this.heap.length;
    let i = idx;
    while (true) {
      let largest = i;
      const l = 2 * i + 1;
      const r = 2 * i + 2;
      if (l < n && this.heap[l].isHigherThan(this.heap[largest])) largest = l;
      if (r < n && this.heap[r].isHigherThan(this.heap[largest])) largest = r;
      if (largest !== i) {
        this._swap(i, largest);
        i = largest;
      } else break;
    }
  }
  heapify(entries) {
    this.heap = entries.map((e, i) => new HeapEntry(e.priority, e.itemId, e.payload, -i));
    for (let i = Math.floor(this.heap.length / 2) - 1; i >= 0; i--) {
      this.heapifyDown(i);
    }
  }
  insert(priority, itemId, payload) {
    this.seq++;
    this.heap.push(new HeapEntry(priority, itemId, payload, -this.seq));
    this.heapifyUp(this.heap.length - 1);
  }
  extractMax() {
    if (!this.heap.length) return null;
    if (this.heap.length === 1) return this.heap.pop();
    const max = this.heap[0];
    this.heap[0] = this.heap.pop();
    this.heapifyDown(0);
    return max;
  }
  peek() {
    return this.heap[0] || null;
  }
  getTopK(k = 6) {
    const copy = new MaxHeap();
    copy.heap = [...this.heap];
    const out = [];
    for (let i = 0; i < Math.min(k, copy.heap.length); i++) {
      out.push(copy.extractMax());
    }
    return out;
  }
  isEmpty() {
    return this.heap.length === 0;
  }
  getStats() {
    const top = this.peek();
    return {
      size: this.heap.length,
      topPriority: top ? Number(top.priority.toFixed(2)) : 0,
      topItemId: top ? top.itemId : null,
      orderPreview: this.getTopK(6).map((e) => ({
        jobId: e.itemId,
        title: e.payload.title,
        priority: Number(e.priority.toFixed(2))
      }))
    };
  }
}

/* -------------------- SEARCH ENGINE COORDINATOR -------------------- */
class RuralSearchEngine {
  constructor(data) {
    this.jobTrie = new Trie();
    this.trainingTrie = new Trie();
    this.schemeTrie = new Trie();
    this.globalTrie = new Trie();
    this.invertedIndex = new InvertedIndex();
    this.jobTable = new HashTable(31);
    this.trainingTable = new HashTable(31);
    this.schemeTable = new HashTable(31);
    this.jobHeap = new MaxHeap();
    this.build(data);
  }

  computeJobPriority(job, relevance = 0) {
    const base = Number(job.priority_score || 50);
    const vacBonus = Math.min(Number(job.vacancies || 1), 15) * 0.8;
    const salBonus = Math.min(Number(job.salary_max || 0) / 5000, 10);
    const recencyBonus = 10.0; // Sample snapshot fresh
    let deadlineBonus = 4.0;
    if (job.deadline) {
      const daysLeft = Math.floor((new Date(job.deadline) - new Date()) / 86400000);
      if (daysLeft < 0) deadlineBonus = -35;
      else if (daysLeft <= 14) deadlineBonus = 8;
    }
    return Number((relevance * 14 + base * 0.55 + vacBonus + salBonus + recencyBonus + deadlineBonus).toFixed(2));
  }

  build(data) {
    const heapEntries = [];
    for (const job of data.jobs) {
      const priority = this.computeJobPriority(job);
      const copy = { ...job, heap_priority: priority };
      this.jobTable.insert(job.job_id, copy);
      const meta = { type: "job", id: job.job_id, title: job.title, subtitle: job.company };
      this.jobTrie.insert(job.title, meta, 3);
      this.globalTrie.insert(job.title, meta, 3);
      this.jobTrie.insert(job.category, meta, 1);
      String(job.skills_required || "").split(",").forEach((s) => {
        const clean = s.trim();
        if (clean) {
          this.jobTrie.insert(clean, meta, 1);
          this.globalTrie.insert(clean, meta, 1);
        }
      });
      this.invertedIndex.indexDocument(`job:${job.job_id}`, {
        title: [job.title, 4.0],
        skills: [job.skills_required, 3.0],
        category: [job.category, 2.5],
        company: [job.company, 2.0],
        location: [job.location, 2.0],
        description: [job.description, 1.2],
        eligibility: [job.eligibility, 1.0]
      });
      heapEntries.push({ priority, itemId: job.job_id, payload: copy });
    }
    this.jobHeap.heapify(heapEntries);

    for (const t of data.trainings) {
      this.trainingTable.insert(t.program_id, { ...t });
      const meta = { type: "training", id: t.program_id, title: t.title, subtitle: t.training_centre };
      this.trainingTrie.insert(t.title, meta, 3);
      this.globalTrie.insert(t.title, meta, 3);
      this.trainingTrie.insert(t.skill_name, meta, 2);
      this.globalTrie.insert(t.skill_name, meta, 2);
      this.invertedIndex.indexDocument(`training:${t.program_id}`, {
        title: [t.title, 4.0],
        skill: [t.skill_name, 3.5],
        centre: [t.training_centre, 2.0],
        location: [t.location, 2.0],
        description: [t.description, 1.2],
        eligibility: [t.eligibility, 1.0]
      });
    }

    for (const s of data.schemes) {
      this.schemeTable.insert(s.scheme_id, { ...s });
      const meta = { type: "scheme", id: s.scheme_id, title: s.name, subtitle: s.short_code };
      this.schemeTrie.insert(s.name, meta, 3);
      this.globalTrie.insert(s.name, meta, 3);
      this.schemeTrie.insert(s.short_code, meta, 3);
      this.globalTrie.insert(s.short_code, meta, 3);
      this.invertedIndex.indexDocument(`scheme:${s.scheme_id}`, {
        name: [s.name, 4.0],
        code: [s.short_code, 4.0],
        category: [s.category, 2.5],
        ministry: [s.ministry, 1.5],
        description: [s.description, 1.4],
        eligibility: [s.eligibility, 1.2],
        benefits: [s.benefits, 1.2]
      });
    }
  }

  autocomplete(prefix, scope = "all", limit = 8) {
    if (scope === "jobs") return this.jobTrie.autocomplete(prefix, limit);
    if (scope === "training") return this.trainingTrie.autocomplete(prefix, limit);
    if (scope === "schemes") return this.schemeTrie.autocomplete(prefix, limit);
    return this.globalTrie.autocomplete(prefix, limit);
  }

  searchJobs({ q = "", location = "", category = "", minSalary = null, maxSalary = null } = {}) {
    const t0 = performance.now();
    const matched = new Map();
    const cleanQ = q.trim();
    const candidateIds = cleanQ
      ? this.invertedIndex.searchMultiple(cleanQ).filter((h) => h.docId.startsWith("job:")).map((h) => {
          const id = Number(h.docId.split(":")[1]);
          matched.set(id, h);
          return id;
        })
      : this.jobTable.keys();

    const tempHeap = new MaxHeap();
    let lookups = 0;
    for (const id of candidateIds) {
      const job = this.jobTable.search(id);
      lookups++;
      if (!job) continue;
      if (location && !job.location.toLowerCase().includes(location.toLowerCase())) continue;
      if (category && job.category.toLowerCase() !== category.toLowerCase()) continue;
      if (minSalary !== null && job.salary_max < minSalary) continue;
      if (maxSalary !== null && job.salary_min > maxSalary) continue;
      const hit = matched.get(id);
      const rel = hit ? hit.score : 0;
      const pri = this.computeJobPriority(job, rel);
      tempHeap.insert(pri, id, {
        ...job,
        relevance_score: rel,
        heap_priority: pri,
        matched_terms: hit ? hit.matchedTerms : []
      });
    }
    const results = [];
    while (!tempHeap.isEmpty()) results.push(tempHeap.extractMax().payload);
    return {
      results,
      trace: {
        elapsedMs: (performance.now() - t0).toFixed(3),
        tokens: cleanQ ? this.invertedIndex.tokenize(cleanQ) : [],
        indexHits: candidateIds.length,
        hashLookups: lookups,
        topPriority: results[0] ? results[0].heap_priority : 0
      }
    };
  }

  searchTrainings({ q = "", location = "", centre = "" } = {}) {
    const t0 = performance.now();
    const matched = new Map();
    const cleanQ = q.trim();
    const ids = cleanQ
      ? this.invertedIndex.searchMultiple(cleanQ).filter((h) => h.docId.startsWith("training:")).map((h) => {
          const id = Number(h.docId.split(":")[1]);
          matched.set(id, h);
          return id;
        })
      : this.trainingTable.keys();
    let lookups = 0;
    const out = [];
    for (const id of ids) {
      const item = this.trainingTable.search(id);
      lookups++;
      if (!item) continue;
      if (location && !item.location.toLowerCase().includes(location.toLowerCase())) continue;
      if (centre && item.training_centre.toLowerCase() !== centre.toLowerCase()) continue;
      const hit = matched.get(id);
      out.push({ ...item, relevance_score: hit ? hit.score : 0, matched_terms: hit ? hit.matchedTerms : [] });
    }
    out.sort((a, b) => (cleanQ ? b.relevance_score - a.relevance_score : 0) || a.title.localeCompare(b.title));
    return { results: out, trace: { elapsedMs: (performance.now() - t0).toFixed(3), hashLookups: lookups } };
  }

  searchSchemes({ q = "", category = "", source = "all" } = {}) {
    const t0 = performance.now();
    const matched = new Map();
    const cleanQ = q.trim();
    const ids = cleanQ
      ? this.invertedIndex.searchMultiple(cleanQ).filter((h) => h.docId.startsWith("scheme:")).map((h) => {
          const id = Number(h.docId.split(":")[1]);
          matched.set(id, h);
          return id;
        })
      : this.schemeTable.keys();
    let lookups = 0;
    const out = [];
    for (const id of ids) {
      const item = this.schemeTable.search(id);
      lookups++;
      if (!item) continue;
      if (category && item.category.toLowerCase() !== category.toLowerCase()) continue;
      if (source === "verified" && !item.is_verified) continue;
      if (source === "sample" && item.is_verified) continue;
      const hit = matched.get(id);
      out.push({ ...item, relevance_score: hit ? hit.score : 0, matched_terms: hit ? hit.matchedTerms : [] });
    }
    out.sort((a, b) => (cleanQ ? b.relevance_score - a.relevance_score : 0) || b.is_verified - a.is_verified || a.name.localeCompare(b.name));
    return { results: out, trace: { elapsedMs: (performance.now() - t0).toFixed(3), hashLookups: lookups } };
  }

  globalSearch(q, type = "all") {
    const t0 = performance.now();
    const cleanQ = (q || "").trim();
    const jobsRes = type === "all" || type === "jobs" ? this.searchJobs({ q: cleanQ }) : { results: [], trace: { hashLookups: 0, indexHits: 0, topPriority: 0 } };
    const trRes = type === "all" || type === "training" ? this.searchTrainings({ q: cleanQ }) : { results: [], trace: { hashLookups: 0 } };
    const scRes = type === "all" || type === "schemes" ? this.searchSchemes({ q: cleanQ }) : { results: [], trace: { hashLookups: 0 } };
    const suggestions = cleanQ ? this.autocomplete(cleanQ, "all", 6) : [];
    return {
      jobs: jobsRes.results,
      trainings: trRes.results,
      schemes: scRes.results,
      suggestions,
      trace: {
        query: cleanQ,
        elapsedMs: (performance.now() - t0).toFixed(3),
        tokens: cleanQ ? this.invertedIndex.tokenize(cleanQ) : [],
        trieHits: suggestions.length,
        trieNodes: this.globalTrie.getStats().totalNodes,
        indexHits: jobsRes.results.length + trRes.results.length + scRes.results.length,
        uniqueTerms: this.invertedIndex.getStats().uniqueTerms,
        hashLookups: jobsRes.trace.hashLookups + trRes.trace.hashLookups + scRes.trace.hashLookups,
        loadFactor: this.jobTable.loadFactor(),
        topScore: jobsRes.trace.topPriority || 0,
        totalResults: jobsRes.results.length + trRes.results.length + scRes.results.length
      }
    };
  }

  getStats() {
    return {
      trie: { global: this.globalTrie.getStats(), jobs: this.jobTrie.getStats(), training: this.trainingTrie.getStats(), schemes: this.schemeTrie.getStats() },
      invertedIndex: this.invertedIndex.getStats(),
      hashTable: { jobs: this.jobTable.getStats() },
      maxHeap: { jobs: this.jobHeap.getStats() }
    };
  }
}

window.RuralSearchEngine = RuralSearchEngine;
