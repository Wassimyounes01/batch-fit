![Batch Fit](assets/cover.svg)

# Batch Fit

**Pack independent model requests into the fewest sequential batches.** Set the available token pool and slot count. Batch Fit keeps each request whole and reports how much room each batch leaves.

**[Download ZIP](../../releases/download/v1.0.0/batch-fit-1.0.0.zip)** &nbsp; · &nbsp; [SHA-256](../../releases/download/v1.0.0/SHA256SUMS.txt) &nbsp; · &nbsp; [Release notes](../../releases/tag/v1.0.0)

## Can four requests finish in two rounds?

Imagine two long summaries and two short captions. They reserve 700, 700, 300 and 300 tokens. With two slots, a 1,000-token pool, no padding and one-token blocks, pairing each summary with a caption finishes the queue in **two rounds**. Filling in input order takes three.

- **Plan a nightly batch** — Compare the number of rounds at different slot counts before committing hardware to the job.
- **Catch oversized work** — Check each request with its maximum reply included. Split an oversized document before it reaches the server.

> [!TIP]
> Try `python batch_fit.py --pool 1000 --slots 2 --padding 0 --block 1 600/100 600/100 200/100 200/100`. Each pair is input tokens and reply allowance.

The planner handles up to 12 independent requests. Fewer rounds do not guarantee lower elapsed time on a particular machine.

## Find the missing space in a supposedly full batch

A spreadsheet that adds only the prompt and reply sizes says two 500-token jobs fit in a 1,000-token pool. A server that allocates fixed blocks can require more room.

**Worked example** — Give each of two requests a 400-token prompt and a 100-token reply allowance. Set two slots, 256-token blocks and zero padding. Each 500-token job rounds up to 512. The planner should return two batches at a pool of 1,000 and one batch at 1,024. Keep the prompt and reply limits identical in both trials.

**What you gain** — The reservation list explains exactly why the second job does not fit. You can check the allocation assumptions before shortening useful answers.

**When to keep it simple** — For a single job without rounding, use simple addition. The planner estimates how many batches you need. Hardware and generation time determine how long they take.

[Compare related tools](../../../genesis-suite/blob/codex/initial-release/TOOLS.md) · [Test against your current workflow](../../../genesis-suite/blob/codex/initial-release/WORKFLOWS.md)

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
