# Weekly Update · for the Team
tab: Cover
tags: !share with the team, 1 Dec 2026

Hi team, here's where things stand after this week's work on the sync service. The short version is on this page; the details teammates need to look at are on the pages that follow.

::: yellow In one minute
- The **sync engine** now retries failed uploads with backoff instead of dropping them.
- A **test suite** runs every change against 50 recorded scenarios. All pass.
- **Conflict resolution** picks the most recent edit by timestamp, with a manual-merge fallback for true conflicts.
- Average sync time dropped from **4.1 s to 1.3 s** on the test dataset.
:::

| Number to quote | Result |
|---|---|
| Sync time (50 runs) | 1.3 s average (was 4.1 s) |
| Dropped uploads | 0 (was ~8% under flaky network) |
| Conflict auto-resolve rate | 92% |

===

# What Changed This Week
tab: Changes
tags: !step 1, retry logic

- Uploads now retry up to 5 times with exponential backoff (1s, 2s, 4s, 8s, 16s) before being queued for manual retry.
- A background worker drains the retry queue every 30 seconds.

::: warn What broke on the first attempt
The first version retried immediately with no backoff, which hammered the server during an outage and made things worse. Backoff fixed it.
:::

| Scenario | Before | After |
|---|---|---|
| Stable network | ok: 100% delivered | ok: 100% delivered |
| Flaky network (20% drop) | no: 82% delivered | ok: 100% delivered |
| Server outage (30s) | no: queue grows forever | ok: drains after outage ends |

===

# What I Need From You
tab: For the team
tags: !questions, next steps

?? Does the conflict-resolution rule (most recent edit wins) match what you need for your use case? | yes / no, notes
?? Any edge case you've hit that isn't in the 50 test scenarios? | describe it
?? When can you try the staging build? | day / time

[ ] Read the "What Changed" page
[ ] Answer the 3 questions above
[ ] Try the staging build this week

>> Done when: everyone has tried the staging build and the open questions are answered.
