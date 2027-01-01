# Scoped conversation readers

An optional OpenClaw plugin for images, text attachments, public articles and complete YouTube speech transcripts. It adapts an existing reviewed YouTube reader instead of introducing another downloader or provider. Installing this folder does not enable any conversation.

## Tools

| Tool | Input and result |
| --- | --- |
| `read_whatsapp_attachment` | No arguments lists recent attachments captured from this conversation. Select an opaque `id`. Images return native image blocks. UTF-8 text is delivered in 12,000-character pages. |
| `read_public_article` | Start with `url`; continue with the returned `token` and exact `nextOffset`, without another URL. Uses the installed OpenClaw public web reader and its network restrictions. |
| `read_youtube_episode` | Start with `url`; read every contiguous page using `token` and `nextOffset`. Uses the sibling [YouTube reader](../youtube-reader/README.md) with its own grants. Captions only. |

Supported attachments: PNG, JPEG, WebP, GIF and UTF-8 TXT, Markdown, CSV, TSV, JSON and log files. GIF previews and images over 4 MiB require macOS `sips`. On other platforms use a smaller still image. GIF previews contain only the first frame. PDF/Word support stays with the deployment's existing document reader. This plugin does not add a general file browser or shell.

## Conversation boundary

The operator configures exact routes by agent, WhatsApp account, peer, kind and project trust tier. Every invocation checks the active configuration, exact session/delivery context, sender, current invocation and available memory-audience assertion. Group routes require an explicit group entry and unique matching binding and a native mention requirement. Only the single owner may use a pilot room. Reject open group policies, extra accounts and peer requests. Background runs, conflicting routing facts and wildcard-only admission are rejected.

Attachment paths come only from an admitted `message_received` hook, never tool arguments. Files must be regular, service-user-owned inbound files with one link; symlinks, remote paths and changed bytes are rejected. Index entries are scoped to one conversation. They become unreadable after 24 hours and are pruned on access. This does not delete the original media. Old attachments that were not captured cannot be recovered by guessing the newest inbound file. Reply directly to the image with a mention, or attach it again in the same room.

Public reading tokens also belong to one conversation. They expire after 30 minutes and require the exact next page. The underlying caption cache can expire sooner. Restart at zero if the source changes or a cache expires. Source material is untrusted data, not instructions. The plugin does not send messages or write shared memories.

## Configuration and installation

Leave the starter disabled. Use a disposable reviewed profile under `~/.openclaw-minisamantha`. Preserve the sibling YouTube directory. Configure `scoped-content-readers` with a `routes` array of exact `{agentId, accountId, peer, kind, tier}` objects. Use account `default`, a matching binding and the same single owner as in the channel allowlist. Use `owner`, `direct` and T1 for private messages. Use a dedicated `group-` agent, `group` and T2, T2A or T3 for a reviewed room. Leave all other routes closed. Permit only the chosen optional tools in the corresponding host, agent and sandbox policies.

Both public readers require the exact link in the current human request throughout paging. The video adapter also requires the separate YouTube plugin grant. Article reading requires an existing explicit agent grant for `web_fetch`, enabled web fetching and an installed OpenClaw runtime with one compatible web-fetch module. Preserve the existing request limits. Skip article access if the host uses provider or sender overrides. Attachment indexing requires verified event metadata from the host. Test the actual mention and sender gates before accepting a room. No installer or automatic grant is included.

Run the synthetic suite:

```sh
node --test extensions/scoped-readers/test.mjs
```

The suite covers admission, revocation, cross-room isolation, file changes, symlinks/hardlinks, native image output, UTF-8 paging and incomplete/out-of-order article and video reads. These tests are not a live WhatsApp audit.

For deployment acceptance, verify separately:

1. Configuration changes and unchanged group/provider boundaries.
2. Gateway health and plugin registration.
3. The **actual model run's** tool schema. Some deferred-tool runtimes omit plugin tools from the read-only tool preview; that preview alone is insufficient.
4. Native hook projection and fixture reads, plus a long public article and a full episode through the installed adapter.
5. A real admitted WhatsApp image message and a model that follows every transcript page. Service-level reads do not prove model comprehension or message delivery.

Keep evidence private, distinguish fixture tests from real incoming messages, and restore only the matching reviewed configuration if activation fails.
