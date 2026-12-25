# Product specification

```text
Work as agent-product-architect. Use the skill product-specification.
Read every record in "inputs" first. Keep to the instructional blueprint. If it is wrong, say so.

Product: [NAME]
Pages and paper: [NUMBER, LETTER AND/OR A4]
Teaching order: [UNITS TAUGHT SO FAR, IN ORDER]
Exception words taught: [LIST]
Existing file to compare with: [PATH, OR "NONE"]

In "content", give learner, objective, phonics_scope, pages, qa_criteria, decodable, taught_units
and taught_exceptions. Put only the words the child reads in each page's "text". Put adult
directions and picture notes in other fields.
Set "position" to go, change or stop. Say in "summary" why.
List every point where the research, the decision or the old file disagree. Do not choose silently.
If "next" shows "rework", answer each finding by its number.
```

A `decodable: true` specification is refused if one word is untaught.

Optional: draft with the owner's phonics-planet plugin first (its teaching order and product builder), then save the result here. The plugin approves nothing. Its output passes the same checks and QA. Do not copy its lesson map or shop data into this repository.
