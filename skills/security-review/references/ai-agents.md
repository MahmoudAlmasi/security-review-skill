# AI apps and agents (the project under review uses an LLM)

Read when the project calls an LLM API, defines tools/functions for a model, runs an
agent loop, uses MCP servers, or renders model output.

## Map additions
Add to the map: every place **untrusted text** enters a prompt (user chat, web pages,
emails, documents, tool results, retrieved chunks), and every **tool** the model can
call, with its side effect (read / write / send / delete / pay / execute).

## Checks
1. **Prompt injection to tool abuse.** Can text from an untrusted source reach a prompt in which the model can call a tool with side effects? If yes and there is no human confirmation or allow-list on that tool, report it. The "untrusted source" and the tool must both be named in the finding.
2. **Excessive tool power.** Tools that run shell, arbitrary SQL, arbitrary HTTP, write files, or send email/messages with model-chosen arguments. Prefer narrow tools with validated parameters.
3. **Confused deputy.** Agent holds one credential for all users; tool calls do not carry the end user's identity or permission check. Another user's data returned because retrieval or memory is not filtered by user/tenant.
4. **Output as input.** Model output rendered as HTML/Markdown with raw HTML or links (XSS, data exfiltration through image URLs), executed as code, or passed to SQL/shell without treating it as untrusted.
5. **Data in context.** Secrets, API keys, system prompts with credentials, or other users' data placed in the model context. Logs that store full prompts with personal data.
6. **MCP / plugins / skills.** Third-party servers or skills with broad filesystem or network access; tool descriptions that come from an untrusted source; auto-approve settings; secrets in config checked into the repo.
7. **Loops and cost.** No limit on agent steps, tokens, or tool calls per request; user-controlled prompts that can burn budget.
8. **Retrieval stores.** Documents ingested from untrusted sources into a store shared across users; no provenance or access labels.

## Evidence for findings here
A prompt-injection finding needs: the exact line where untrusted text enters the prompt,
the exact line where the tool is registered, and the absence of a confirmation or
allow-list between them. If the model's behaviour is the only link ("the model might
follow it"), the finding is **Needs Manual Verification, Confidence: Medium** unless
the tool is destructive and fully unguarded, in which case it can be High.
