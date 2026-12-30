![Batch Fit](assets/cover.svg)

# Batch Fit

**Pack independent model requests into the fewest sequential batches.** Set the available token pool and slot count. Batch Fit keeps each request whole and reports how much room each batch leaves.

**[Download ZIP](../../releases/download/v1.0.0/batch-fit-1.0.0.zip)** &nbsp; · &nbsp; [SHA-256](../../releases/download/v1.0.0/SHA256SUMS.txt) &nbsp; · &nbsp; [Release notes](../../releases/tag/v1.0.0)

## Four requests, two slots

Use Python 3.10 or newer. No packages, model or credentials required.

```sh
python batch_fit.py --pool 1000 --slots 2 --padding 0 --block 1 500/100 500/100 300/100 300/100
```

Each pair gives the **rendered prompt tokens / maximum output tokens**. With these settings the reservations are 600, 600, 400 and 400.

| Strategy | First batch | Second batch | Third batch |
| --- | --- | --- | --- |
| Fill in input order | 600 | 600 + 400 | 400 |
| **Batch Fit** | **600 + 400** | **600 + 400** | Done |

The output uses zero-based job indices. Here it returns `[0, 2]` followed by `[1, 3]`. The first request always runs in the first batch.

## Use real budgets

Pass the full prompt count after the chat template, tool definitions and any other tokens. Subtract context reserved for foreground work from the pool before planning. The default settings add 32 positions per job and round up to a multiple of 256. Tune both for your server.

```python
from batch_fit import plan
schedule = plan([[940, 128], [620, 256], [2500, 512]], pool=4096, slots=2)
for batch in schedule["batches"]:
    print(batch["indices"], batch["free"])
```

**Scope.** This exact search handles 1–12 independent jobs sharing a free pool. Wait for a batch to release its context before starting the next one. Jobs can change order. Do not use it when one request depends on another. The optimization minimizes batch count. Actual latency also depends on your model and hardware.

Run `python -B -m unittest -v`. The tests compare 40 generated cases with every ordering of six jobs and cover rounding, oversized jobs and ties.
