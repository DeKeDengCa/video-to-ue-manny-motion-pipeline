# Vlog and Issue Entry Template

Use this structure for new issue entries:

```markdown
## YYYY-MM-DD - Short title

**Context:** Where this happened.

**Symptom:** What failed or looked wrong.

**Root cause:** Verified cause, or `Unknown` if not proven.

**Fix:** Exact change, command, setting, or asset replacement.

**Verification:** Command output, JSON result, screenshot, or concrete runtime observation.

**Prevention:** What should be kept in scripts/docs/tests to avoid recurrence.

**Related files:** Paths and UE asset names.
```

For a narrative technical vlog, use:

```markdown
## Stage title

What was attempted, why this step mattered, what failed, what changed, and how it was verified.
```

Do not paste long logs. Quote only the short line needed to identify the failure.
