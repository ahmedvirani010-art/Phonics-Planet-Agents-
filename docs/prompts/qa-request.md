# QA request

## First: the separate reviewer

1. Run `guided_run.py review`. It makes a folder with the work and its sources only.
2. Start the agent `independent-qa-reviewer`. Give it the folder path and nothing else.
3. Save its answer unchanged as a file. Run `guided_run.py findings`.

One review for each version. To get a new one, correct the work.

## Then: the person

For the person who checks the work. It must not be the person or session that wrote it.

```text
Reviewer: [NAME AND ROLE]
Record, version and hash: [FROM "next" OR "status"]
Review: [THE "review_type" THAT "next" SHOWS]

Use the skill educational-quality-assurance. Check every page and every word the child reads.
Read the findings of the separate reviewer after your own check, not before.
Read words aloud: the word checker sees spelling, not sound.
Give each finding a severity (S1 to S4), the page, the evidence and the correction.
Verdict: pass, fail, needs_revision or blocked. Say what is missing if it is blocked. Any open S1 or S2 means no pass.
```

Save the answer with `verdict`, `findings`, `blocking_issues`, `human_reviewer`, `answers`,
`target_record_id` and `target_content_hash`.

`answers` holds a reply to each S1 or S2 finding that you do not accept:
`[{"finding": 1, "answer": "WHY IT IS NOT A PROBLEM"}]`. Without it, a pass is refused.
