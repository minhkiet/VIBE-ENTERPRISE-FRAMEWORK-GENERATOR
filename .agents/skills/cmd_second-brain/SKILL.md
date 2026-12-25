---
name: cmd_second-brain
description: "Second Brain - Tối ưu tiết kiệm token, xác thực thông tin có trích dẫn và đề xuất cho AI tránh lặp lại"
---

# Command: /second-brain

Use this skill when the user invokes `/second-brain` or asks to recall, verify, or capture verified knowledge into the workspace Second Brain.

## Operating Loop
1. **Suggest (Token-saving + Anti-repetition)**: Call `second_brain_suggest` with a `session_id` and `max_tokens=600` before reading large files.
2. **Verify (Anti-hallucination)**: Call `second_brain_verify` before stating project or domain facts; surface any `stale_warnings`.
3. **Remember (Deduplicated)**: Call `second_brain_remember` after resolving bugs or finalizing architecture decisions.

See full protocol in [ai_second-brain](../ai_second-brain/SKILL.md).
