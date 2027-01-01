# Kit validation

## Review of an agent in real use, 1 January 2027

Automated maintainer change based on `b51bda0`. One managed OpenClaw agent, not installed with this kit, was reviewed read-only with its operator. Exact results are private. The [review method](skills/install-minisamantha/references/existing-agent.md) separates this evidence from a fresh installation.

| Check | Evidence |
| --- | --- |
| Seen in real use | WhatsApp linked and connected, gateway on loopback with a token, mentions required in every open room of the account in use, GPT-6.1 Sol selected, one scheduled job succeeded |
| Changed in the kit | The health report now fails when the running gateway and the command line have different versions. Go-live and restart pages ask for a firewall, key-only remote login, a backup away from the computer and comparison of start times. |
| GPT-6.1 Sol video summary | [One public Finnish episode](extensions/youtube-reader/README.md#compare-models) through Codex at medium effort, compared with Opus 5.5 in Claude Code. Replaces the "NOT RUN" for Sol summaries in the next section. Either model through a live OpenClaw or WhatsApp is still NOT RUN. |
| NOT RUN, real use | Denied people, separation between chats, message delivery, restart drill, restore, emergency stop |
| NOT RUN, fresh installation | Everything in the two lists above that needs a phone, a model answer, a sandbox or a restart |

## Default model and YouTube summaries, 1 January 2027

Maintainer change based on `407a909`. `configure.py` now selects GPT-6.1 Sol when no model is named. Login, catalogue and billing checks are unchanged, and a new profile still has no verified model until they pass.

| Check | Evidence |
| --- | --- |
| Default selection | Synthetic CLI metadata: no option selects `sol61`, `--voice` alone selects no model, and applying still needs the billing confirmation |
| Opus 5.5 summaries in Claude Code | [Mixed results](extensions/youtube-reader/README.md#compare-models): two of three videos summarised, one blocked twice |
| NOT RUN | GPT-6.1 Sol summaries, either model through a live OpenClaw or WhatsApp |

## Real OpenClaw starts and managed operation, 1 January 2027

Automated maintainer review based on `7be278f`. Earlier tests simulated OpenClaw and missed four faults that stopped a real installation. All four are fixed.

| Fault found with the real program | Fix |
| --- | --- |
| OpenClaw 2026.12.18 and 2026.12.26 rejected the generated profile because of the removed `heartbeat` setting | Setting removed |
| The profile named a sandbox image, `bookworm-slim`, that these releases no longer build. Found by reading the release's build script | Changed to `trixie-slim` |
| The first gateway start adds `modelPolicy` to the profile, after which the kit's own policy check stopped every installation | The scaffold sets it, limited to the selected model |
| The guide required a linked phone before it allowed the QR login | The status check now runs after the scan |

| Check | Evidence |
| --- | --- |
| Real CLI, 2026.12.18 and 2026.12.26, Node.js 26.15.1 on Linux | Profile valid, credential reference resolved, no Doctor findings, audit 0 critical and one expected warning |
| Real gateway, both releases | Closed starter started on loopback, policy check still passed, one scheduled command ran. Repeated in [CI](.github/workflows/test.yml) by [this check](tests/real_gateway_check.py) |
| Calendar and market copies | Synthetic calendar with repeating, all-day, private and cancelled events; redirects, private addresses, oversized and unsafe input. On 2026.12.26, a real scheduled job fetched one public Atom feed. |
| Monday note schedule | 2026.12.26 with its WhatsApp plugin accepted the job and resolved delivery to the synthetic owner. It was never run: no model and no phone. |
| Job description releases, capability card, health report | Synthetic Git releases, approval mismatch, rollback, and a check that the report holds no names, numbers or job names. The health report also read a real 2026.12.26 gateway. |
| NOT RUN | Linked phone, model turn, Docker sandbox and image build, service installation, restart drill, real private calendar, backup restore, billing on a real account, independent review |

## Public archive and reader compatibility, 1 January 2027

Automated maintainer review of the integration based on `9c72951`. The three previous topic snapshots match the trees already published in the main history. The optional [scoped readers](extensions/scoped-readers/README.md) use the starter's own policy and sibling video reader. No deployment configuration is included.

| Check | Evidence |
| --- | --- |
| Python 3.12.13 and 3.14.6 on macOS, Node.js 26.15.1 LTS | 93 tests on each interpreter. This includes wrappers for 20 YouTube, 8 public archive, 38 scoped reader and 4 room speech tests. |
| Public archive | Synthetic JSON and event-stream replies. Seven operations, request restrictions, revoked access, invalid responses and owner installation order. |
| YouTube | Eight sequential caption pages, including a late correction. The first line carries the next offset for text-only consumers. A missing page, a different revision or a clipped source cannot establish complete coverage. |
| Provider adapters | Local pi-ai 1.10.0 serialized both tools and a synthetic YouTube result for GPT-6.1 Sol and Claude Opus 5.5 at medium effort. The [adapter check](scripts/check_reader_adapters.mjs) stops before transmission. |
| Publication | Gitleaks 8.30.1 reported zero findings in the locally reachable public history, metadata and working tree. The noreply check passed. |
| Live acceptance | NOT RUN for this revision. Hosted inference, summary quality, public network responses, OpenClaw plugin loading, WhatsApp dispatch, incoming media, restore and independent review remain separate checks. |


## Single handoff and Node.js 26.15.1 LTS, 23 December 2026

Automated maintainer review against public base `1bdfda5`. The [offline rehearsal](skills/install-minisamantha/references/t2a.md) uses fictional documents, synthetic transport data and local callbacks. It opens no listener and leaves the starter profile unchanged.

| Check | Result |
| --- | --- |
| Python 3.12.13 and 3.14.6 on macOS, Node.js 26.15.1 | All 92 tests passed on each interpreter with Gitleaks enabled. This includes wrappers for 18 reader and four room-clip tests. |
| Single-step handoff | 19 tests across the gate and reference adapter. Eight racing requests shared one worker call and one reply. A restart did not reopen the grant. Changed criteria or sources, sender conflicts and revoked access blocked the affected operation. |
| Worker calls / reply attempts | Approved 1/1, quote only 0/0, replay 0/0, cancelled before dispatch 0/0, cancelled during work 1/0. These are counts at simulated boundaries. |
| Runtime | The repository pin, both extension engine ranges and the disposable installation check agree on the default Node.js release. Patched 24.x installations retain compatibility. |
| Publication checks | Gitleaks 8.30.1 reported zero findings in local history, current files and commit metadata. The noreply email policy passed. |
| Live integration and independent review | NOT RUN. Real identity resolution, suppression of the default dispatcher, worker isolation, provider calls, device delivery and the running service's Node.js version require separate verification. |

Run [the publication checks](PUBLICATION.md) and [the offline test commands](skills/install-minisamantha/references/t2a.md#try-it-without-a-phone) at the reviewed revision. Validate independent assessment separately from delivery permissions.

## Finnish voice and plan selection, 23 December 2026

This revision builds on public base `344a696`. Run `python3 -B -m unittest discover -s tests -v`. All 81 tests passed locally on macOS under Python 3.12 and 3.14 with Node 24 and the publication scanner available. The count includes Python wrappers around the Node suites.

| Area | Checked | Still needs the operator’s device |
| --- | --- | --- |
| [Whisper Medium](skills/whisper-medium-fi/README.md) | Real FFmpeg Ogg/Opus encoding and decoding of a generated tone, duration and path guards, synthetic timestamp and glossary checks, mocked model inference | Install weights and a working Finnish system voice. Pass the spoken round trip. Test owner delivery, privacy and failure behaviour. |
| [Room clips](extensions/whisper-room/README.md) | Four Node tests cover bindings, mentions, private in-memory IDs, limits, expiry, revoked access, changed files and peer denial | Verify actual events, host tool policy and current audience before activation. |
| [Model selection](skills/install-minisamantha/references/subscription.md) | Synthetic CLI metadata and disposable profiles cover both exact models, refused routes, confirmation, per-agent pins, config drift and a private rollback copy | Validate the actual CLI, plan coverage, billing controls and quota with a current login. |
| ChatGPT-guided installation | Checked repository links and offline commands | Perform a supervised clean installation on the selected OS. |

No real voice notes, glossary data, account logins or provider calls are needed for CI. A passed codec test does not measure recognition accuracy. The four room tests can also be run with `node --test extensions/whisper-room/test.mjs`.

## T2A and video reader, 23 December 2026

Automated maintainer review of the proposed update to public base `5f570d3`, including the dedicated-host revision below. See the commit containing this entry for the exact files. Independent human review and live commissioning remain open.

| Check | Result | What it establishes |
| --- | --- | --- |
| Python 3.12.13 and 3.14.6 on macOS | 64 tests passed on each | Includes the Python wrapper for the Node suite. Gitleaks enabled. |
| [T2A](skills/install-minisamantha/references/t2a.md) | Offline demo and nine tests passed | Closed scaffold, role and target checks, concurrent and duplicate claims, cancellation, expiry, revocation and ledger persistence. No WhatsApp ingress adapter installed. |
| [YouTube reader](extensions/youtube-reader/README.md) on Node 24.24.0 | 18 tests passed | Synthetic URLs, web and VTT responses, scope checks, revocation, source timing and paging, mocked media processes. No provider traffic or real transcription. |
| Gitleaks 8.30.1 | Zero findings in local publication checks | Scans reachable history, files, commit metadata and email policy. These checks cannot establish all disclosure risks. |
| [OpenClaw 2026.12.18](https://github.com/openclaw/openclaw/releases/tag/v2026.12.18) | Release and interface review | Checked package engines, WhatsApp policy and channel status, CLI flags and v2 tool context. Real CLI validation of this revision and loaded plugin behaviour are NOT RUN. |
| Live acceptance | NOT RUN | No phone, model, gateway change, real video download, group activation, host restart or production restore. Test the actual OS, account, sandbox, device and rollback before deployment. |

Reproduce with [publication checks](PUBLICATION.md), the [offline demo](skills/install-minisamantha/references/t2a.md) and `node --test extensions/youtube-reader/test.mjs`. Unavailable prerequisites can skip tests outside CI. Confirm the reported counts.

## Dedicated-host revision, 22 December 2026

| Check | Result | Limits |
| --- | --- | --- |
| Python tests on macOS, 3.12.13 and 3.14.6 | 54 passed on each interpreter | Temporary profiles and synthetic identities. Platform detection on Linux and WSL2 simulated. |
| Optional reader, `node --test extensions/youtube-reader/test.mjs` | 2 passed | Existing reader, offline fixtures. No media or external traffic required. |
| New profile preflight | Exercised on macOS | Reports account, runtime and profile warnings. Does not verify a physically dedicated host. |
| WhatsApp policy and listener checker | Synthetic tests passed | Closed, link, owner and pilot. Rejected stale or ambiguous reports, unexpected accounts, wrong owner, disabled listener, unsafe profile, wildcard access, policy drift and extra rooms. |
| [OpenClaw 2026.12.17](https://github.com/openclaw/openclaw/releases/tag/v2026.12.17) | Release, documentation and source reviewed | No real CLI schema or plugin test on this release. The real-CLI results below belong to older revisions. |
| Live service and recovery | NOT RUN | No phone linked. No live model or channel, sandbox verification, service restart, network isolation, remote login, Linux/Windows deployment or restore exercise. |

Run [the host checklist](skills/install-minisamantha/references/dedicated-hosts.md), [local CLI check](skills/install-minisamantha/references/local-check.md), [WhatsApp stages](skills/install-minisamantha/references/whatsapp.md) and [acceptance tests](skills/install-minisamantha/references/acceptance.md) before relying on a deployment. Record the exact revision and versions for every retest.

## Earlier kit checks

Date: 2026-10-10. This is a validation of the **starter kit**, not a deployed MiniSamantha.

- Thirteen Python tests passed: ten scaffold tests (requested model/empty fallback lists; initially disabled channels; T4/T5 absence; no sole-agent fallback; separate group workspaces and tool denial; sandbox defaults; invalid identity/tier rejection; duplicate/extra-field rejection; private file permissions/no overwrite; symlink target refusal) and three packaging tests (relative links, manual Claude wrapper, and selected private-identifier checks).
- Portable `install-minisamantha` SKILL.md passed the skill-creator frontmatter/structure validator.
- A generated profile with synthetic owner and T2–T5 identities passed `openclaw config validate --json` on OpenClaw `2026.9.8`, with no schema warnings. Validation used explicit temporary state/config paths, not the running Samantha profile.
- A non-deep security audit of that disabled temporary profile returned 0 critical, 1 warning, and 1 informational finding. The warning concerns unconfigured trusted reverse proxies; the intended baseline stays loopback-only without a reverse proxy. This is not a live-host or active-channel audit.
- The Claude Code wrapper is a manual-invocation project skill; live invocation has not been tested.

Not run: provider authentication/inference, WhatsApp linking or message delivery, live group admission/isolation, sandbox execution, persistent service setup, reboot, backups/restore, or full host security review. The deployment acceptance checklist remains mandatory. No production configuration or channel was changed, and no repository was published.

## Quality refresh — 2026-10-12

Reviewed operational lessons from Samantha's October 2026 updates. Updated the generated group instructions for current-target selection, old-media handling, recovery, and attribution; added deployment acceptance scenarios for the corresponding runtime behavior and strict mentions. Added a brief AI Act caution plus operator-side tekoalyasetus and Finnish-language suomen-kieli recommendations, checked against upstream material and Commission guidance.

All 13 offline tests and the portable skill validator passed again. The scaffold code and model/tool/channel configuration were unchanged; schema validation and the temporary-profile audit above remain results from 2026-10-10, not new live checks. New behavioral scenarios, companion workflows, and the legal assessment itself have **not** been run. No production profile, patch, model, service, or external repository was changed.

## Work and licence refresh — 2026-10-12

Compared the kit with the core of Samantha's role as described in the October 2026 talk (pp. 3–4, 9, 11–13): an AI employee must be complex, repeatable, and reliable, and does recurring drafting work for its owner. Added four owner-only playbooks (question set, challenge memo, newsletter draft, research note), which the scaffold now copies into the owner workspace at mode 600; a `first-jobs.md` reference covering tiers, group jobs, sender-roster limits, and a weekly quality review; a seven-rules table in the README marking each rule as config, behavioral, or procedure; a three-level kill switch in the runbook; matching acceptance items; a Finnish summary; the MIT licence; and a GitHub Actions workflow running the offline tests.

All 16 offline tests passed (three new: owner-only private playbooks, playbook structure, licence present). The model, tool, sandbox, channel, and routing configuration is unchanged apart from the added owner-workspace files. Playbooks, kill-switch levels, and the new acceptance items have **not** been run on a live deployment; schema validation and the temporary-profile audit remain results from 2026-10-10.

## Publication hardening — 2026-10-12

Base revision: `220d52124253e04e37805c2f0d2605ba7213e0be` (the new public repository, two reachable commits), plus the publication-hardening working tree. Added SECURITY.md, full-history/working-tree/metadata scanning, QR linking instructions, version/evidence labels, rights-review responsibilities, and network-stop clarification. GitHub private vulnerability reporting was verified enabled. The scaffold and generated permissions/model/routing are unchanged.

- Gitleaks 8.30.1, verified official macOS arm64 archive: all reachable base history, the changed working tree, raw commit metadata and noreply email policy passed with zero findings. The pinned CI workflow repeats the scan on the published revision; its run identifies that exact SHA. Historical private archives, inaccessible old objects/caches and other people's clones are outside this scan.
- All 25 tests passed with the pinned scanner available; this includes clean-history success, detection of a deleted fake secret, an uncommitted fake secret, a secret on another branch, a fake secret in commit metadata, private-email rejection, and refusal of shallow history. Without the scanner, seven integration tests are explicitly skipped, not passed. The portable skill validator and whitespace checks also passed.
- An independent AI-assisted desk review found three documentation ambiguities: account/profile verification after QR login, conflicting strict-mention activation criteria, and shared npm-install destinations. All were corrected and rereviewed. This was not an external human audit and did not exercise a live gateway.
- OpenClaw 2026.10.2 version and channel-login help were inspected read-only. The earlier 2026.9.8 schema/audit evidence is historical; it was not repeated against the newer runtime. No QR login, model call, service or production configuration change was performed.

Live deployment acceptance, independent external human review and independent rights clearance: **NOT RUN / NOT ESTABLISHED**. The maintainer must resolve publication rights for any new third-party material or name/endorsement claims; automated review cannot approve them.

## Security guidance refresh — 2026-10-22

Base revision: `5422569e9d9300c3f9cbc0b326a39a8fe2f157a1`, plus this guidance and publication-check change. Reviewer role: implementing AI assistant; no independent human or live deployment audit. Public Node.js release information, OpenClaw's published 2026.10.6 release/npm engine metadata, and upstream operator documentation were checked. The installation example now selects 2026.10.6 with a supported patched Node line instead of the historical 2026.9.8 schema reference.

Added a maintenance checklist for actual service runtimes, installed dependency reachability, host-side memory hooks, bounded operator approvals, image replacement, backup/rollback and channel verification. Linked it from the installer and existing controls, and extended the operator acceptance checklist. The scaffold code, generated model/tool/sandbox/routing configuration, persona and playbooks are unchanged. No private deployment configuration, identifiers, logs, conversations or runtime patches were added.

- All 27 offline tests passed with the pinned Gitleaks scanner available, including privacy checks and all eight scanner integration tests; no skipped tests.
- The first PR check exposed an existing email-policy false positive for GitHub's temporary merge committer. The publication checker now accepts only the exact public system noreply address in addition to user noreply addresses. Regression tests reject lookalike addresses and a private author even when the committer is the allowed system identity; secret scanning still covers the entire commit.
- Gitleaks 8.30.1 from the verified official macOS arm64 archive passed the full fetched base history, changed working tree, commit metadata and noreply email policy with zero findings. Final-commit scanning and the published CI run identify the exact revision being released. These checks do not establish anonymity or runtime security.
- The documentation diff and relative links were reviewed, and whitespace checks passed. Published stable fixes, dated minimums, procedural recommendations and unverified deployment behavior are labeled separately.

New-release scaffold schema validation, live model/channel/group isolation, optional plugin behavior, Docker containment and restore tests: **NOT RUN** in this documentation refresh. The earlier compatibility evidence remains historical. Complete the updated acceptance checklist on the chosen release before activating a deployment.

## Disposable CLI and credential checks — 2026-10-22

Base revision: `f05c10c40dfcf6e33e96662f8f7724468822df8a`, plus this local-check/scaffold update. Reviewer role: implementing AI assistant; no independent external human audit. The exact tested checker/scaffold bytes have combined SHA-256 `55f19828fc9863408bf4f5ba7e845459076bd98ed8d9903d344ee541b3e5ece4` (scaffold bytes followed by checker bytes). The published commit and CI identify the complete repository revision.

New profiles use a file-backed gateway SecretRef and explicitly disable system browser-profile import. Added an optional local checker and plain-language warning dispositions. Model, agent tool restrictions, sandbox policy, loopback binding, disabled heartbeat cadence, and closed channels are preserved. Production groups still require verified ingress tests; no custom runtime patch, new GitHub workflow, scheduled scan, or repository rule was added. No private deployment material was included.

The actual CLI run used official Node **24.22.1** on macOS arm64 (download checked against the official SHA-256 manifest) and isolated npm OpenClaw **2026.10.6**, CLI build `fe06181`. Package install scripts and optional dependencies were omitted for this disposable CLI-only test. No existing installation was updated, gateway started, channel linked, or model authenticated. Synthetic state covered owner, unbound placeholder, T2 and T3 agents, with all channels disabled.

| Check | Result | Observed evidence |
| --- | --- | --- |
| `config validate --json` | `PASS` | Exit 0, valid config, no schema warnings |
| `secrets audit --check --json` | `PASS` | Exit 0; one reference resolved; zero plaintext-config, unresolved, shadowed or residue findings |
| Secret file missing / mode 644 / symlink | `PASS` (rejection tests) | Each separate synthetic case returned exit 2, `REF_UNRESOLVED`, one unresolved reference; normal private file returned exit 0 |
| `doctor --lint --json` | `WARN` | Exit 1; 36 checks run, 30 skipped, 10 warning findings: browser-import-disabled (1), disabled heartbeat rows (4), loopback node hosting (1), restricted skill workshop (4) |
| `security audit --json` | `WARN` | Exit 0; 0 critical, 1 warning (`gateway.trusted_proxies_missing`), 1 informational attack-surface finding |
| Overall local check | `REVIEW` | Exit 1; warnings remain visible and no repair was applied |
| Offline suite | `PASS` | 38 tests, no skips, including secret-file permissions/non-disclosure, isolated environment, failure handling and all eight scanner integration tests |
| Live gateway/model/WhatsApp/strict mentions | `NOT RUN` | No inference from CLI/schema checks to live admission behavior |
| Docker execution, restore, Node 26 runtime | `NOT RUN` | Configuration and upstream requirements are not execution evidence |

See [warning dispositions](skills/install-minisamantha/references/local-check.md#read-the-result). Doctor's skipped checks are not passes. The clean credential result means no plaintext credential was found in the scanned config stores; the separate secret file itself is plaintext protected by local permissions and disk encryption. Missing/permissive/symlink tests verify resolver rejection, not a live gateway startup or authentication exchange.

Publication uses the existing pinned Gitleaks 8.30.1 full-history/working-tree/metadata checks and privacy/link tests; the final-commit scan and existing CI record their result against the published revision. No new automated infrastructure is needed by an ordinary installer. External independent human review and live deployment acceptance remain **NOT RUN**.
