# Optional model comparisons

The published experiment is fully offline. The separate `live.py` adapter supports an embedding baseline and a model judge. Neither has been evaluated against a live provider for this study.

These examples perform a dry run. No requests are sent.

```sh
python3 live.py --mode judge --model MODEL_ID --smoke
python3 live.py --mode embedding --model EMBEDDING_MODEL_ID
```

For an optional remote experiment, use a trusted provider with a versioned HTTPS base URL in `LAB_API_BASE` and an appropriate bearer token in `LAB_API_KEY`. Keep both in the environment. The judge requires a `chat/completions` endpoint with strict JSON schema. The vector baseline requires `embeddings` and uses cosine similarity between serialised task lists.

Adding `--send` authorises requests that can incur charges. Start with `--smoke` for two pairs. A complete run makes up to 432 requests per method, one per pair. Only the two synthetic lists are sent for evaluation. Do not insert private transcripts or credentials into the source files.

The ignored `.local/` directory holds a response cache and reports. Resume with the same arguments after a transient failure. For independent repetitions use fresh working copies and record fixed model versions. Elapsed times refer to the original requests. The adapter does not estimate prices. No live responses are included in the repository.
