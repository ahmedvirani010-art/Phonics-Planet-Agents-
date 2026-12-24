# QA request

For the person who checks the work. It must not be the person or session that wrote it.

```text
Reviewer: [NAME AND ROLE]
Record, version and hash: [FROM "next" OR "status"]
Review: [EDUCATIONAL, OR CLAIMS IN LISTING AND MARKETING]

Use the skill educational-quality-assurance. Check every page and every word the child reads.
Read words aloud: the word checker sees spelling, not sound.
Give each finding a severity (S1 to S4), the page, the evidence and the correction.
Verdict: pass, fail or needs_revision. Any open S1 or S2 means no pass.
```

Save the answer with `verdict`, `findings`, `blocking_issues`, `human_reviewer`,
`target_record_id` and `target_content_hash`.
