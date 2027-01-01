# Sources, compatibility, and deliberate deviations

Prepared 2026-10-10; quality, companion-workflow, and first-jobs review updated 2026-10-12; public security sources refreshed 2026-10-22. Product details change: recheck the installed version and authoritative documentation before executing an installation. This kit contains newly written templates and policies, not private source files or a redistribution of the presentation.

## Runtime and handoff rehearsal, 23 December 2026

- [Node.js 26.15.1 LTS](https://nodejs.org/en/blog/release/v26.15.1) is the default for this review. Check the [release index](https://nodejs.org/dist/index.json) and [OpenClaw runtime requirements](https://docs.openclaw.ai/install) before updating the pin.
- The [offline adapter](../scripts/t2a_adapter.py) exercises a small subset of the input shapes used by OpenClaw 2026.12.18. See [message delivery](https://github.com/openclaw/openclaw/blob/v2026.12.18/extensions/whatsapp/src/inbound/message-delivery.ts), [normalisation](https://github.com/openclaw/openclaw/blob/v2026.12.18/extensions/whatsapp/src/inbound/message-normalization.ts) and [mention extraction](https://github.com/openclaw/openclaw/blob/v2026.12.18/extensions/whatsapp/src/inbound/extract.ts). Check the actual release and host path before any live integration.

## Voice and subscription selection, 23 December 2026

See [model selection and billing checks](subscription.md) and [local Finnish voice](../../whisper-medium-fi/README.md). Interface review uses [OpenClaw v2026.12.18](https://github.com/openclaw/openclaw/tree/v2026.12.18), including local TTS, media scope, model metadata and auth. Historical fixed-model references below describe earlier revisions only.

## User-supplied design sources

- Sami Miettinen, **What Samantha does all day — and what I never let her touch**, Vibe Coding Finland meetup, Verk, 7 October 2026, 17-page presentation. Especially pp. 3–4 (the three tests and her daily work, which shaped the starter playbooks), pp. 6–8 (tiers, routing, boundaries), p. 9 and p. 15 (the box and the kill switch), p. 11 (memory), pp. 12–13 (rules/starter), pp. 14–15 (Q&A).
- Operating experience from the author's own Samantha deployment and the installed OpenClaw 2026.9.8 documentation informed the conservative policy. No real group IDs, owner contact data, credentials, operational configs, or private memories are copied into this kit.
- Operational lessons from Samantha's October 2026 updates on context, recovery, strict mentions, and image attribution informed the 2026-10-12 refresh. Their portable lessons and new acceptance scenarios are included; version-specific runtime patches and production privileges are not. The documented production results were not rerun as part of this documentation update.

Presentation claims are historical design context, not evidence that a new deployment has the same controls. The talk describes both a compact two-agent architecture and stronger separate-machine isolation in Q&A; this kit does not claim one Mac with Docker reproduces the latter. Historical prices, hardware aspirations, and red-team results are not guarantees or current product specifications.

## Authoritative implementation references

- [OpenClaw hardened baseline](https://docs.openclaw.ai/gateway/security/hardened-baseline) and [security overview](https://docs.openclaw.ai/gateway/security): local authentication, tool restrictions, requester controls and trust boundaries.
- [Per-agent entries and routing](https://docs.openclaw.ai/gateway/config-agents/entries-and-multi-agent): `agents.entries`, exact peer bindings, explicit ownership, and multi-agent behavior.
- [Tool policy](https://docs.openclaw.ai/gateway/config-tools/tool-policy): allow/deny precedence, tool groups, and sandbox gates.
- [Docker sandbox](https://docs.openclaw.ai/gateway/sandboxing/docker-backend) and [image setup](https://docs.openclaw.ai/gateway/sandboxing/images-and-setup): tool containment and host/runtime limitations.
- [WhatsApp](https://docs.openclaw.ai/channels/whatsapp): room admission, sender authorization, account overrides, mention/reply activation, and self-chat behavior.
- [OpenClaw skills](https://docs.openclaw.ai/tools/skills): workspace skill discovery and per-agent allowlists.
- [OpenClaw context engines](https://docs.openclaw.ai/concepts/context-engine) and [Lossless Claw](https://github.com/martian-engineering/lossless-claw): recommended optional context management, not a preinstalled component or a security audit.
- [YouTube transcript plugin candidate](https://github.com/JonFerminBot/openclaw-youtube-transcript) and [yt-dlp](https://github.com/yt-dlp/yt-dlp): upstream references for a reviewed transcript retrieval backend. Documentation inspected; code/dependencies and MiniSamantha compatibility have not been audited or tested. No automatic installation is recommended.
- [OpenAI runtimes in OpenClaw](https://docs.openclaw.ai/providers/openai/runtimes) and [authentication](https://docs.openclaw.ai/providers/openai/authentication): model references, runtime selection and separate authentication/billing routes.
- [OpenAI GPT‑5.6 Sol documentation](https://developers.openai.com/api/docs/models/gpt-5.6-sol): official model identity. It does not establish access for a particular operator's account or subscription.
- [Backups](https://docs.openclaw.ai/install/backups), [updates](https://docs.openclaw.ai/cli/update), and [restart recovery](https://docs.openclaw.ai/gateway/restart-recovery): verify against the installed release before use.
- [Claude Code skills](https://code.claude.com/docs/en/skills): project-local skill wrapper and manual-only invocation.
- [Tailscale on macOS](https://tailscale.com/docs/install/mac): supported remote-administration installation choices.
- [tekoalyasetus](https://github.com/samimiettinen/tekoalyasetus): recommended operator-side organisational-use assessment workflows; documentation reviewed, not executed or certified here.
- [suomen-kieli](https://github.com/samimiettinen/suomen-kieli): recommended Finnish-language companion; upstream README and skill source consulted, not installed or runtime-tested here.
- [Commission AI Act scope guidance / Article 2](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-2) and [risk overview](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai): sources for the brief organisational-use caution, checked 2026-10-12. Reassess applicable law at deployment time; this kit supplies no legal opinion.

OpenClaw details above were checked against the documentation bundled with installed release `2026.9.8`; the web references are the corresponding live pages. Claude Code skill discovery/manual invocation and the exact GPT‑5.6 Sol model page were also checked online. Online docs can move ahead of that local version.

QR/publication refresh, 2026-10-12: local OpenClaw `2026.10.2` version and `channels login --help` inspected without starting login. The [current CLI guide](https://docs.openclaw.ai/cli/channels) and [WhatsApp guide](https://docs.openclaw.ai/channels/whatsapp) support the documented QR, profile/account, exec restriction and proxy caveats. This does not revalidate the scaffold against 2026.10.2 or exercise live login. Current documentation describes WhatsApp as a separately packaged plugin; when changing releases, verify that release's official plugin packaging/version rather than installing an unpinned dependency or assuming the historical layout still applies.

## Security-source refresh — 2026-10-22

- [Node.js October security release](https://nodejs.org/en/blog/vulnerability/october-2026-security-releases): published fixes and release-line floors, including CVE-2026-111497. This is upstream vulnerability information, not evidence of exploitation in a MiniSamantha deployment.
- [OpenClaw v2026.10.6 stable release](https://github.com/openclaw/openclaw/releases/tag/v2026.10.6) and [exact npm package metadata](https://registry.npmjs.org/openclaw/2026.10.6): patched Node engine requirement and released Docker-runtime update. The npm `latest` tag resolved to 2026.10.6 on the review date; no beta/main-only change is presented as a released fix.
- [Plugin lifecycle and hooks](https://docs.openclaw.ai/tools/plugin), [exec approvals](https://docs.openclaw.ai/tools/exec-approvals), [update CLI](https://docs.openclaw.ai/cli/update), and [Doctor CLI](https://docs.openclaw.ai/cli/doctor): operator diagnostics and the distinction between tool policies, host hooks, and approval behavior.
- [OSV](https://osv.dev/) and [GitHub Advisory Database](https://github.com/advisories): lookup sources for exact installed dependencies; neither an exhaustive MiniSamantha bill of materials nor a clean deployment scan is claimed here.

The [maintenance checklist](security-maintenance.md) derives conservative operator requirements from these sources. The two-decision admission workflow is this project's procedural recommendation, not an upstream guarantee of prompt count. No additional runtime, plugin, agent tool, private configuration, or deployment-specific patch is included. Publication checks and disposable CLI validation are recorded separately in [validation evidence](../../../VALIDATION.md). Actual deployment/channel/model/sandbox/restore validation remains the operator's responsibility.

## Local compatibility and credentials — 2026-10-22

Checked against the documentation shipped with npm release `2026.10.6`, with corresponding release-pinned upstream sources:

- [SecretRef contract](https://github.com/openclaw/openclaw/blob/v2026.10.6/docs/gateway/secrets/secretref-contract.md) and [supported credential fields](https://github.com/openclaw/openclaw/blob/v2026.10.6/docs/reference/secretref-credential-surface.md): file provider, `singleValue` mode, private-file checks, and `gateway.auth.token` support.
- [Secrets CLI](https://github.com/openclaw/openclaw/blob/v2026.10.6/docs/cli/secrets.md), [Doctor lint](https://github.com/openclaw/openclaw/blob/v2026.10.6/docs/cli/doctor/lint.md), and [security CLI](https://github.com/openclaw/openclaw/blob/v2026.10.6/docs/cli/security.md): read-only checks, structured result interpretation, and cold versus deep audit.
- [Environment paths](https://github.com/openclaw/openclaw/blob/v2026.10.6/docs/help/environment.md) and [heartbeat configuration](https://github.com/openclaw/openclaw/blob/v2026.10.6/docs/gateway/config-agents/heartbeat-compaction-and-streaming.md): disposable profile overrides and the still-supported disabled cadence.

The real released CLI accepted the changed scaffold and resolved its token; negative file-resolution checks were also run. Browser import is explicitly disabled. These are new-profile checks, not an existing-installation migration or proof of live group isolation. The [local checker](local-check.md) uses no model credentials and records untested boundaries explicitly.

## What this kit does not claim

- No MemoriLabs: the optional file graph is a replacement data convention, not the same engine.
- Native transcripts plus backups by default; Lossless Claw and a transcript-first YouTube reader are recommended optional additions, not installed or live-tested components.
- Read-only owner tools and **zero group tools**, narrower than full Samantha.
- T4/T5 blocked, rather than interacting with hostile users.
- No browser automation, email, M365, eToro, media generation or specialist agents. No recurring task runs unless the operator adds one of the two [optional jobs](calendar-and-market.md).
- No live channel, model, Docker-isolation, restore, or Claude Code execution certification from static tests. Those belong to the operator's acceptance run.

The skill-creation workflow influenced the packaging: a small operator workflow with separately loaded references, reusable assets, an explicit-invocation adapter, and an offline-tested scaffold. No safety claim depends on skill text alone.

## Dedicated hosts and WhatsApp review, 23 December 2026

- [OpenClaw stable release](https://github.com/openclaw/openclaw/releases/tag/v2026.12.18), [installation](https://docs.openclaw.ai/install) and [Windows guidance](https://docs.openclaw.ai/platforms/windows) underpin the dated version check. WSL2 is the path selected for this POSIX kit.
- [WSL systemd](https://learn.microsoft.com/windows/wsl/systemd), [Tailscale SSH](https://tailscale.com/kb/1193/tailscale-ssh) and [remote gateway access](https://docs.openclaw.ai/gateway/remote) describe platform and transport boundaries.
- [WhatsApp](https://docs.openclaw.ai/channels/whatsapp), [channels CLI](https://docs.openclaw.ai/cli/channels), [gateway status response](https://github.com/openclaw/openclaw/blob/v2026.12.18/src/gateway/server-methods/channels.ts) and [WhatsApp adapter](https://github.com/openclaw/openclaw/blob/v2026.12.18/extensions/whatsapp/src/channel.ts) inform the single-account checks. Newer status shapes require revalidation.
- [Gateway security](https://docs.openclaw.ai/gateway/security) explains why one gateway represents a single trust boundary. The owner-only pilot and strict native-tag tests are project requirements.
- The pinned [tool context](https://github.com/openclaw/openclaw/blob/v2026.12.18/src/plugins/tool-types.ts), [context construction](https://github.com/openclaw/openclaw/blob/v2026.12.18/src/agents/openclaw-tools.plugin-context.ts) and [WhatsApp rules](https://github.com/openclaw/openclaw/blob/v2026.12.18/docs/channels/whatsapp.md) inform the optional reader checks. The host must separately verify native mentions.

These references support design and source review. See [validation](../../../VALIDATION.md) for tests performed.
