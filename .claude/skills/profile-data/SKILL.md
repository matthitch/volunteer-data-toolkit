---
description: Use when the user asks to profile, check, explore, or find problems in a CSV or data file.
---

# Profile a data file

Find data quality problems in a CSV and explain them in plain English, ranked by impact.

## Privacy rule (read first)

The data may contain personal info. Both commands print raw values: names, emails, and phone numbers in the duplicate tables, and full rows in the invalid email section.

- Never print, quote, or paste full rows or raw values into the chat.
- Do not echo the command output back to the user.
- Show only: IDs (like `V0018`), row numbers, column names, and counts.
- To describe a problem, name the pattern, not the value. Say "email contains a space" or "email has no domain", not the email itself.
- If the user asks to see actual values, remind them the data may hold personal info and ask them to confirm first.

## Steps

### 1. Find the file

- Use the path the user gave. If none, look in `data/` and ask which file if there is more than one.
- Confirm the file exists before running anything.

### 2. Run both tools

From the repo root, with the venv active (`.\.venv\Scripts\Activate.ps1`):

```powershell
python -m toolkit.profile <path>
python -m toolkit.dedupe <path>
```

If the venv is missing, run `.\.venv\Scripts\python.exe -m ...` directly. If that fails too, tell the user and point them to the setup steps in CLAUDE.md. Do not install packages without asking.

Notes on the output:

- `profile` reports row count, null rate per column, likely duplicates, and invalid emails.
- `dedupe` splits duplicates into **confirmed** (same email, or same name and phone) and **possible** (same name only, needs review).
- `row_a` and `row_b` count from 0. CSV line = row + 2.
- `profile` also includes the duplicate check, so count each duplicate pair once, not twice.

### 3. Rank the issues by impact

Rank roughly in this order, then adjust by count:

1. **Confirmed duplicates.** They inflate headcounts and hours, and cause double contact.
2. **Invalid emails.** Those people cannot be reached.
3. **High null rates in key columns** (ID, name, email, phone). Over 10% is worth flagging.
4. **Possible duplicates.** Need a human to review.
5. **Other nulls or format issues** in less important columns.

Skip any category with zero issues. Give it one line at the end: "No problems found in: ...".

### 4. Summarize

Use this shape. Keep sentences short.

```
File: <path>  |  Rows: <n>

Top issues
1. <Issue name>: <count>
   What it means: <one plain sentence>
   Examples: <up to 5 IDs or row numbers, no values>
   Suggested fix: <one concrete step>

2. ...

No problems found in: <categories>
```

Good suggested fixes are specific, for example:

- Duplicates: "Merge each group and keep the record with the earliest signup date and summed hours."
- Invalid emails: "Trim spaces and lowercase emails. Then flag the rest for manual follow-up."
- Nulls: "Ask the coordinator to fill in phone numbers for these IDs, or mark them as unknown."
- Inconsistent casing: "Standardize names with title case before matching."

End with one line offering a next step, like writing a cleaning script for the top issue.
