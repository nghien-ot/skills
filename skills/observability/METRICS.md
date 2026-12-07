# Metric pitfalls

## Queries

- Absolute timestamps are plain integers; a fractional timestamp fails to parse.
- Check the metric's type first with the CLI's metadata lookup. Summing a `rate` without its count form gives a meaningless number, and any per-request normalisation built on it is wrong too.
- The tag list truncates, so a tag key can look absent only because of truncation. Probe a key with a scoped metric query, never with the tag list alone.
- Tag keys can't be guessed: `instance-type` and `instance_type` are different keys, and only one may be populated. Probe each candidate spelling.
- Some tags are disabled server-side, which forces a metric to blend environments. A blended metric can't support a production before/after comparison; say so when a metric can't be scoped.
- Envelope differences: a raw API endpoint may wrap its payload in a `data` object, while the higher-level command returns it flat, and some commands need an explicit flag to return per-group states.

## Kubernetes

- Filter container-scoped metrics by container name; sidecars in the same pod otherwise inflate the values several-fold.
- Group fleet queries by replica set, not pod name, because pod churn exceeds the series limits. Group by pod name only for a small set of named pods.
- A new replica-set hash means the pod template changed, which isn't necessarily the image: an env var or a resource-limit change mints a new hash too.
- For slowly converging metrics (memory ramping over days), bin pods by age against replica-set windows instead of trusting fleet averages. Report how many pods qualified, and say so when none were old enough.

## Comparisons

- Control for the daily cycle: compare matching hours of the day, and normalise per request. Never compare raw totals across windows.
- Prefer a natural experiment, such as one host or one replica set that served both sides of a boundary.
- Back every "flat" finding with a sensitivity check: show that the measure moves when something real changes (peak hour versus trough). A measure too aggregated to detect the effect size makes "no change" meaningless.
