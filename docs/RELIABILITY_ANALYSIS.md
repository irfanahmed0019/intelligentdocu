# Reliability analysis: making an LLM answering system dependable

This is the written answer to the assessment's common challenge, "Think Like a GenAI Engineer". The scenario: an LLM app that answers from external information sometimes gives confident wrong answers, retrieves irrelevant text, returns an unexpected format, suffers slow or failing APIs, and gives different results for the same query.

IntelligentDocu has the same shape (retrieve, then generate), so each point below says what the current code already does and what it does not. Nothing here is a claim about measured improvement unless it cites a file.

## 1. Root causes

| Symptom | Likely causes |
|---|---|
| Confident wrong answers | The model fills gaps from its own knowledge. The retrieved text is related but does not contain the answer. Two documents disagree and the model picks one. A document contains instructions the model follows. The citation looks right but the sentence is not in that passage. |
| Irrelevant retrieval | Chunk boundaries split the answer from its context. The query uses different words than the document (hurts keyword search) or a rare exact term (hurts dense search). A follow-up question such as "what about the warranty?" has no topic of its own. Nearest-neighbour search always returns something, even when nothing is relevant. |
| Unexpected output format | Free-text generation. No schema. The model adds prose around JSON, omits a field, or returns the wrong type. |
| Slow or failing external APIs | Provider rate limits (Voyage free tier was observed at 3 requests per minute), provider outages, no timeout, no retry, one slow call blocking the whole request. |
| Same query, different results | Sampling in the LLM, a rewriter that is itself an LLM call, changing index contents, provider-side model updates. Exact FAISS search and BM25 are deterministic for the same index. |

## 2. How to investigate

1. **Log every stage of a failing request.** Original question, rewritten query, retrieved chunk IDs with scores, the exact prompt, the raw model output, and the validated result. IntelligentDocu already returns `original_question` and `retrieval_query` in each answer and logs the rewrite; it does not store prompts or raw model output.
2. **Separate retrieval from generation.** Look at the retrieved chunks first. If the right passage is not in the top 5, it is a retrieval problem and prompt changes will not help. If it is there and the answer is still wrong, it is a generation problem. `evaluation/run_evaluation.py` and `evaluation/compare_retrievers.py` measure retrieval alone (Hit@5, MRR@5).
3. **Keep a labelled query set** and re-run it after every change. The repo has 10 queries in `evaluation/queries.json`; that is enough to catch breakage, not enough to prove quality.
4. **Reproduce nondeterminism** by running the same query repeatedly and comparing retrieved IDs (should be identical) and answers (may differ).
5. **Check latency per stage** (embed, search, rewrite, generate) before optimising anything. The current code does not record timings.

## 3. Proposed pipeline

```mermaid
flowchart TD
    Q[User question] --> V{Valid input?}
    V -- no --> E1[Clear error to user]
    V -- yes --> RW[Rewrite follow-up using history]
    RW -- call fails --> RW2[Use original question]
    RW --> R
    RW2 --> R
    R[Retrieve top-k chunks] --> T{Enough relevant evidence?}
    T -- no --> U[Say it cannot answer]
    T -- yes --> G[Generate JSON answer with source IDs]
    G --> S{Valid schema?}
    S -- no --> RT[Retry once, then fail clearly]
    S -- yes --> C{Cited IDs exist and answer cites at least one?}
    C -- no --> U
    C -- yes --> A[Answer with citations]
```

What exists today, stage by stage:

| Stage | In the code today | Not in the code |
|---|---|---|
| Input validation | Pydantic limits (question 1 to 4000 characters), upload checks | |
| Rewrite | Rewriter with history; an empty or failed rewrite falls back to the original question | |
| Retrieval | Dense top-5 with exact FAISS search; BM25 exists only for evaluation | Score cutoff, hybrid search, reranking |
| Relevance gate | Gemini is told to set `answered` to false when evidence is missing; no chunks means no Gemini call | A similarity threshold. In the recorded evaluation the top scores overlap (answerable queries 0.44 to 0.67, unanswerable 0.43 and 0.45, from `evaluation/retrieval_results.json`), so no cutoff separates them and none was added |
| Structured output | Gemini is called with a JSON response schema (`answered`, `answer`, `source_ids`); the code checks fields and types | Retry on malformed output. A bad response raises an error |
| Citation check | Source IDs are checked against the chunks actually supplied; an invented ID is dropped; an answer with no valid ID becomes unanswered; unanswered results carry no sources | Check that the cited passage really supports each sentence |
| Prompt-injection | Prompt says document text is untrusted data | Any filter on the documents themselves |
| External API failures | Voyage client retries up to 3 times with a 90 s timeout; Gemini 429 and 5xx are retried (3 attempts in all) and then returned as HTTP 503 with `Retry-After` | A timeout setting for Gemini, retries for the rewriter, caching |
| Determinism | Exact search; no randomness in retrieval | A fixed low temperature (the code does not set one) |

## 4. Validating accuracy and reliability

- **Retrieval:** Hit@5 and MRR@5 on a labelled set, as already done (dense 1.00 / 1.00, BM25 0.75 / 0.69 on the 10-query set, see `EVALUATION_REPORT.md`). Grow the set and the document collection before trusting the numbers.
- **Answer support:** today this was checked by hand on the evaluation answers. A stronger check is a second model or entailment test that asks "is this sentence supported by the cited text?", with human spot checks on a sample.
- **Abstention:** a set of questions the documents cannot answer. The evaluation has two (`Who invented the keyboard?` and `What is the current price of a computer?`); the model abstained on both in live runs. Count wrong answers on this set as the hallucination rate.
- **Format reliability:** the offline tests in `tests/test_generator_checks.py` feed the generator empty, non-JSON, wrong-typed and invented-citation responses and check each one is rejected or downgraded.
- **Consistency:** repeat the same queries and compare retrieved IDs and answers.
- **Failure handling:** `tests/test_api.py` checks the status code for each bad upload and each pipeline failure.

## 5. What fixes which problem

| Problem | Best lever | Why |
|---|---|---|
| Model uses outside knowledge, ignores injected instructions | Prompt engineering | Rules in the prompt are the first defence (present) |
| Invented citations, malformed output | Application logic | Validation in code is reliable where a prompt is only a request (present) |
| Right passage not retrieved | Retrieval improvements | Chunking, hybrid search, reranking, a larger test set (none of these exist yet except fixed chunking) |
| "Nothing relevant found" | Application logic plus retrieval | A similarity cutoff, tuned on labelled data, plus the model's own abstention |
| Provider failures | Application logic | Timeouts, retries with backoff, clear status codes |
| Run-to-run variation | Model settings | Lower temperature; fixed index version |
| Weak reasoning over several passages | Model selection | A stronger model, at higher cost and latency |

## 6. When the system cannot answer confidently

It should say so and show nothing it cannot support. In the current code: no retrieved chunks, no usable text, `answered: false` from the model, or an answer without a valid citation all produce `answered: false`, an explanatory message, and an empty source list. The Streamlit app and API return this as a normal response, not an error. A provider failure is different: the user gets an error, and the honest message there is "try again", not a guess.

Remaining risk: a model can set `answered: true` and cite a real but irrelevant source. Citation validation catches invented IDs, not weak support.

## 7. Trade-offs

| Choice | Gain | Cost |
|---|---|---|
| Top-k of 5 instead of more | Lower latency and cost, less distraction for the model | May miss the answer |
| Reranker or hybrid search | Better recall and precision | Extra model call or index, more code |
| Second-model answer check | Catches unsupported sentences | Roughly doubles generation cost and adds latency |
| Retries and fallbacks | Fewer user-visible failures | Longer worst-case latency |
| Strict abstention | Fewer wrong answers | More "I don't know" on answerable questions |
| Local embedding model | No API limits or key | Hosting, memory, setup |
| Flat exact index | Exact results, no tuning | Slower on very large collections |

For a small internal corpus like this project's, the cheap, high-value steps are the ones already in place. A tuned similarity cutoff is the next one to try, but it needs a larger labelled set first, because the scores of answerable and unanswerable questions overlapped in the 10-query run. Reranking and a second-model checker are worth adding only if measurements on a larger labelled set show the simpler pipeline is not enough.
