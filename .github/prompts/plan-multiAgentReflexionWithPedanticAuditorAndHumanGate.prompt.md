## Plan: Multi-Agent Reflexion with Pedantic Auditor & Human Gate

This architecture implements a rigorous quality control loop. A **Developer** agent writes code, an **Executor** applies it, and a **Pedantic Auditor** reviews it against strict standards (DRY, SOLID) and compiler errors. Finally, a **Human Gate** ensures you have the final sign-off.

### Steps
1.  **Define Agent Personas & Prompts**:
    *   **Developer**: Focuses on solving the task and fixing reported issues.
    *   **Executor**: Purely handles tool execution (file I/O).
    *   **Pedantic Auditor**: Uses a strict system prompt: *"You are a senior code reviewer. You are pedantic. You do not let minor style issues slide. You check for syntax errors, SOLID principles, DRY violations, and naming conventions. Output a structured critique with APPROVE or REJECT."*
2.  **Design State Schema**:
    *   Extend `MessagesState` to include `critique_history` (List[str]) and `loop_count` (int).
    *   Ensure `critique_history` persists across loops so the Developer sees *all* previous feedback, preventing regression.
3.  **Construct the State Graph**:
    *   **Nodes**: `Developer`, `Executor`, `Auditor`, `Human_Review`.
    *   **Flow**: `Developer` -> `Executor` -> `Auditor`.
4.  **Implement Feedback Loops**:
    *   **Automated Loop**: If `Auditor` returns `REJECT`:
        *   Append critique to `critique_history`.
        *   Increment `loop_count`.
        *   Route back to `Developer`.
    *   **Human Loop**: If `Auditor` returns `APPROVE`, route to `Human_Review`.
        *   *Interrupt*: Pause execution.
        *   *Resume*: If Human says "Fix X", append to state and route to `Developer`. If "LGTM", route to `END`.
5.  **Safety & Limits**:
    *   Add a `recursion_limit` (e.g., 5) to the automated loop to prevent infinite arguments.

### Further Considerations
1.  **Context Window**: With `critique_history` growing, we might need to summarize older critiques if the conversation gets too long.
2.  **Tool Access**: Only the `Executor` should have write access. The `Auditor` should have read-only access + `check_errors`.
