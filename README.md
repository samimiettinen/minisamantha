# MiniSamantha

Build an OpenClaw agent on a **dedicated Mac, Linux computer or Windows PC with WSL2**. Keep your everyday computer separate. Start with one private owner, a separate WhatsApp identity and a local memory index. Test one room before allowing group use.

[Install with ChatGPT](#install-with-chatgpt) · [Choose an included model](skills/install-minisamantha/references/subscription.md) · [Finnish WhatsApp voice](skills/whisper-medium-fi/README.md) · [Claude Code or manual setup](skills/install-minisamantha/references/install.md)

Start with **GPT-6.1 Sol** at **medium** effort. **Claude Opus 5.5** is the advanced alternative, because Anthropic may charge its use through OpenClaw as extra usage. Use either only when the exact account and OpenClaw route are covered by your monthly plan. [Preview the selection](skills/install-minisamantha/references/subscription.md) before applying it. The installer refuses mixed API-key credentials and missing model inventory. You verify the billing terms and disable overages. No automatic switch to a paid model.

**[T2A offline demo](skills/install-minisamantha/references/t2a.md)** · Try one human-approved handoff locally. Peer requests over WhatsApp stay off. They require a separate gateway integration and a live acceptance test.

## Install with ChatGPT

1. On the **separate computer**, sign in as the standard service user. Download the [repository ZIP](https://github.com/samimiettinen/minisamantha/archive/refs/heads/main.zip) or clone the repo. Review the revision and open the extracted folder. On Windows, work in the WSL2 Linux home directory.
2. In ChatGPT with local project access, select this checkout. In a browser-only chat, share the [public repository](https://github.com/samimiettinen/minisamantha) and run the reviewed commands yourself on the separate host. Share only redacted pass/fail summaries. Keep the WhatsApp QR, phone numbers, OAuth prompts, passwords, private glossary and account details on the machine.
3. Paste this request. Choose your plan before the first online turn.

> Guide me through installing MiniSamantha on a separate computer. Read README.md and skills/install-minisamantha/SKILL.md at this revision. First identify my OS, service login and empty target profile. Give me one step and its expected result at a time. Start with the host check and offline tests. Ask before installing or linking anything. Keep the gateway stopped and WhatsApp closed. Help me check GPT-6.1 Sol or Claude Opus 5.5 against my monthly subscription. Stop if API billing or overages are possible. Ask whether I want local Finnish voice. Verify it with the synthetic test. Let me do sign-in and QR linking myself. Test one owner DM before any room. Finish with rollback instructions and a list of untested items.

Run this first from the repository root on the target machine. It makes no installation changes.

```sh
python3 -B skills/install-minisamantha/scripts/check_host.py
```

## Finnish voice notes and replies

Ask “Mitä me sovittiin?” in a private WhatsApp voice note. [Local Whisper Medium](skills/whisper-medium-fi/README.md) transcribes Finnish. The agent answers in short sentences and the local Finnish voice renders an Ogg/Opus reply. Speech needs no per-minute API. The answering model still receives text and uses your plan. Run the spoken self-test before enabling this option.

For difficult names, compare timestamps, raw words and glossary suggestions separately. The [optional room reader](extensions/whisper-room/README.md) handles an explicitly requested clip in one approved room. It stays off in the starter. No recordings, personal names or private glossaries are included.

## Start here

1. [Prepare the host and separate logins](skills/install-minisamantha/references/dedicated-hosts.md). Choose how you will recover access and administer the machine remotely.
2. [Install the reviewed version](skills/install-minisamantha/references/install.md). Create a fresh disabled profile and test it using synthetic information.
3. [Link WhatsApp and test both allowed and denied messages](skills/install-minisamantha/references/whatsapp.md). Stop at owner-only access if any group test fails.
4. [Add memory and skills one at a time](skills/install-minisamantha/references/capabilities.md). Keep a record of what you enabled and how to undo it.

## Try the included tools offline

| Task | Start here | Default |
| --- | --- | --- |
| Compare two drafts against fixed criteria | [T2A offline rehearsal](skills/install-minisamantha/references/t2a.md) | Count simulated model calls and replies for a valid request, a quote, a replay and two cancellations. Live WhatsApp handoffs require a gateway integration and a separate test. |
| Find an episode, guest or timestamp in the public Neuvottelija archive | [Reader setup](extensions/neuvottelija-reader/README.md) · [Agent instructions](extensions/neuvottelija-reader/skills/neuvottelija-archive/SKILL.md) | Synthetic offline tests. Public MCP access is an optional owner-only extension. |
| Find evidence in a long YouTube video | [Reader setup](extensions/youtube-reader/README.md) · [Agent instructions](extensions/youtube-reader/skills/youtube-transcript/SKILL.md) | Read captions first. Human room grants and private local transcription are separate opt-ins. |

From the repository root, use Python 3.10+ and a supported Node version. These commands do not connect to WhatsApp, YouTube or a model.

```sh
python3 -B skills/install-minisamantha/scripts/t2a_rehearsal.py
python3 -B -m unittest discover -s tests -v
```

**Release review, 23 December 2026.** The installation target is [OpenClaw 2026.12.18](https://github.com/openclaw/openclaw/releases/tag/v2026.12.18). New installations and CI use [Node.js 26.15.1 LTS](https://nodejs.org/en/blog/release/v26.15.1). With nvm, run `nvm use` at the repository root after installing the [pinned version](.nvmrc). The compatibility check still accepts patched 24.x installations from 24.24.0 and stable 26.x from 26.15.1. Check [upstream requirements](https://docs.openclaw.ai/install) and [maintenance guidance](skills/install-minisamantha/references/security-maintenance.md) before installation. Release review and synthetic tests leave live hardware, provider and WhatsApp acceptance to the operator.

**Verification status:** not independently security-certified or live-deployment audited. **T1–T5 are this project's conventions, not built-in OpenClaw security classes.** Offline checks do not prove that a running gateway enforces them. See [validation evidence and untested boundaries](VALIDATION.md) and [private vulnerability reporting](SECURITY.md).

| Compatibility item | Evidence / limitation |
| --- | --- |
| OpenClaw 2026.9.8 | Scaffold schema and disabled-profile audit checked on 2026-10-10; historical reference, not a current security recommendation |
| OpenClaw 2026.10.2 | Local CLI version and channel-login help inspected on 2026-10-12; no full deployment compatibility test |
| OpenClaw 2026.10.6 / Node 24.22.1 | Disposable owner/T2/T3 scaffold accepted by the real CLI on 2026-10-22; file SecretRef resolved; Doctor/audit warnings reviewed. No running gateway tested |
| OpenClaw 2026.12.18, Node 24/26 | Reviewed release and plugin interfaces. Verify the actual host, plugin, linked phone, gateway process and sandbox. |
| OpenClaw 2026.12.18 and 2026.12.26, Node 26.15.1 | CI validates the starter with the real CLI, starts the closed gateway and runs one scheduled command. 2026.12.26 is new: 2026.12.18 stays the installation target for now. |
| `openai/gpt-6.1-sol` (default) or `anthropic/claude-opus-5-5` | Verify one subscription route before starting. The disabled scaffold keeps its legacy placeholder until selection. |
| Live WhatsApp, model, sandbox, restore | Operator acceptance tests required; not established by this repository's CI |

Version and model information ages quickly. Check the target release and advisories before installing; a newer version number alone does not establish compatibility or safety.

## What you get

- [Installation skill](skills/install-minisamantha/SKILL.md): staged setup, approval gates, and handover.
- [Installation runbook](skills/install-minisamantha/references/install.md): prerequisites, model login, WhatsApp, backups, and restart recovery.
- [T1–T5 policy](skills/install-minisamantha/references/security.md): enforced controls versus behavioral instructions.
- [Memory without MemoriLabs](skills/install-minisamantha/references/memory.md): transcripts, source-backed wiki, a small file graph, and portable records.
- [Scoped readers](extensions/scoped-readers/README.md): optional image and UTF-8 attachment reading, public articles and sequential YouTube checks. Each requires separate route and tool approval.
- [Recommended extensions](skills/install-minisamantha/references/recommended-extensions.md): transcript-first YouTube reading and Lossless Claw context management, with scoped rollout and tests.
- [Security maintenance](skills/install-minisamantha/references/security-maintenance.md): patched runtimes, dependency exposure, bounded approvals, and update/restore checks.
- [Optional local compatibility check](skills/install-minisamantha/references/local-check.md): exercise your installed CLI on a disposable starter and read `PASS`, `WARN`, `FAIL`, and `NOT RUN` results.
- [Deployment review](skills/install-minisamantha/references/deployment-review.md): context and recovery requirements, organisational-use checks, and Finnish language quality.
- [Acceptance tests](skills/install-minisamantha/references/acceptance.md): positive and negative tests required before enabling groups.
- [Calendar and Monday market note](skills/install-minisamantha/references/calendar-and-market.md): optional read-only copies of a calendar and public feeds, and a scheduled note to the owner.
- [Always-on service](skills/install-minisamantha/references/always-on.md): start after a restart on macOS, Linux and WSL2, with a pass/fail restart drill.
- [Managed agent](skills/install-minisamantha/references/managed-agent.md): run an agent for someone else with approved updates, rollback and no access to their messages.
- [Review an agent already in use](skills/install-minisamantha/references/existing-agent.md): a read-only order of checks, what each one proves, and the tests that need another computer or a maintenance window.
- [Go-live page](skills/install-minisamantha/references/go-live.md): one page to complete before daily use.
- [First jobs](skills/install-minisamantha/references/first-jobs.md): nine starter playbooks, from guest question sets to a Monday market note, so the deployment does real work within the same limits.
- A standard-library Python scaffold tool, persona/policy templates, and offline regression tests.

## Small by design

| Tier | Context | Starter capability |
| --- | --- | --- |
| T1 | Verified owner, private DM | Selected plan model with read-only workspace access for drafting and memory proposals |
| T2 | Explicitly admitted collaboration group | Same main model; tagged, reply-only analysis of supplied text/code |
| T2A | One human-approved step for a named peer | [Offline handoff](skills/install-minisamantha/references/t2a.md) only. The WhatsApp pilot admits the owner and grants no peer tools. |
| T3 | Explicitly admitted ordinary group | Tagged questions, summaries, and drafting from that room's text |
| T4 | Restricted / abusive context | No admission or reply; owner reviews separately |
| T5 | Unknown / hostile context | No admission, model call, tools, or memory access |

These are **security contexts, not rankings of people**. A familiar person in a group does not get T1 powers. T4/T5 blocking is a conservative MiniSamantha design choice; the presentation's tier labels are not a complete technical specification.

In OpenClaw a reply to the bot, or a quote of it, counts as a mention, and WhatsApp has no setting that turns this off. The first release accepts this in **one room where the owner is the only approved sender**. Anyone else gets silence, tagged or not. Adding another sender to a room first needs a filter that requires a fresh tag, and this kit does not include one. See [the group rule](skills/install-minisamantha/references/security.md#the-group-rule). Owner-only DMs can be deployed separately after their own acceptance tests pass.

The starter agent has no autonomous file writes, shell, web fetching, MCP servers, or cross-session tools. If the operator turns on calendar or market copies, a separate script on the computer fetches them and the agent only reads the files. The operator maintains memory from proposed patches. The optional readers stay disabled until a separate operator review. Replies to an admitted request are the only routine external output. A human publishes drafts elsewhere.

Check [the same video with both models](extensions/youtube-reader/README.md#compare-models) before switching. Test [YouTube reading](extensions/youtube-reader/README.md) in T1 first. Keep context management separate. Lossless Claw is optional and must never pool private and group history. See the [extension guide](skills/install-minisamantha/references/recommended-extensions.md).

## Seven rules, and where the kit implements them

From the talk *What Samantha does all day — and what I never let her touch*. **Config** means the scaffold sets it and tests check it; **behavioral** means a prompt instruction, not a guarantee; **procedure** means the operator does and records it.

| Rule | In this kit | Type |
| --- | --- | --- |
| 1. Give the agent its own identity | Separate standard OS user, new named profile, its own WhatsApp number; never the owner's Apple ID, browser, or email | Procedure; operator acceptance test required |
| 2. Treat every group chat as untrusted input | One agent and workspace per admitted group, all group tools denied, no private files in group workspaces | Config, plus behavioral refusals |
| 3. Isolation beats personality. Fail closed | No model fallbacks, T4/T5 absent from routing, an unbound placeholder agent prevents fallback into T1 | Config |
| 4. Explicit allowlists, no wildcards | Exact owner and group bindings, sender lists, wildcard and malformed IDs rejected by the scaffold | Config |
| 5. She drafts. You press | No send, publish, write, or shell tools; memory changes as diffs the operator applies; every playbook ends with a human step | Config, plus behavioral |
| 6. Logs over config. Verify every change live | Acceptance checklist with recorded evidence, handover record, rerun after every change | Procedure |
| 7. Keep a kill switch you can reach in the dark | [Three levels](skills/install-minisamantha/references/install.md#kill-switch-three-levels): stop, cut network, cut power, from an independent device | Procedure |

## Put it to work

Safe and idle is still a chatbot with a name. After the owner DM passes its tests, run one [starter playbook](skills/install-minisamantha/references/first-jobs.md) on non-sensitive material: a question set for a guest, a devil's advocate memo before a decision, a newsletter draft from transcripts, or a research note. The scaffold copies the playbooks into the owner workspace; the owner agent reads them with its existing read-only tool. Review five outputs a week against each playbook's quality bar and improve the playbook, not the permissions.

## Deployment and installation options

**A small organisational-use caution:** using this installation with an organisation's customer data may bring the deployment and its operator under EU AI Act obligations. Customer data alone does not determine scope or make a system high-risk: purpose, role, and applicable exceptions matter. Do not assume the personal, non-professional-use exception covers organisational work; assess GDPR and confidentiality separately. See the Commission's [scope guidance](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-2) and [risk overview](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai). This is a setup reminder, not legal advice.

Before customer-data use, **run a use-case review with [samimiettinen/tekoalyasetus](https://github.com/samimiettinen/tekoalyasetus)** in the operator's approved environment, starting from a minimised system description rather than raw customer records. If the working language is Finnish, **use [samimiettinen/suomen-kieli](https://github.com/samimiettinen/suomen-kieli)** for drafting and final language review. These are recommended companion workflows, not automatically installed dependencies or compliance certification. See [how to use them](skills/install-minisamantha/references/deployment-review.md).

Read the skill and runbook first. You need a separate standard OS account, Docker-compatible runtime, a verified monthly model plan, and a separate WhatsApp number if using that channel. Start with owner-only access, then one test group. A 16 GB Apple Silicon Mac mini is the baseline; no large local model is installed.

Use an operator-controlled OpenClaw workspace to install this skill at `<operator-workspace>/skills/install-minisamantha/`. Copy the **whole** `skills/install-minisamantha` directory, not only `SKILL.md`. If the operator agent has a skill allowlist, explicitly add `install-minisamantha`. Do not install this operational skill into group-agent workspaces or broaden their permissions to run it. Ask the operator agent:

> Use install-minisamantha to plan a fresh installation on a dedicated host. Inspect only until I approve the exact target profile and installation steps. Check the selected monthly-plan model, exclude MemoriLabs, and fail closed for unknown groups.

For **Claude Code**, this repository includes a project-local `/install-minisamantha` wrapper. Open the repository in Claude Code, review its workspace-trust prompt, and invoke the command explicitly. Claude Code is the supervised installer; OpenClaw remains the deployed gateway, and the selected plan model answers messages. Do not use permission-bypass flags. The wrapper has been statically checked, not exercised in a live Claude Code session.

For a manual installation, follow the [runbook](skills/install-minisamantha/references/install.md).

For WhatsApp, follow the runbook's [QR linking steps](skills/install-minisamantha/references/install.md#qr-linking-operator-terminal-only). QR linking connects the bot's separate WhatsApp account; it does **not** authorize an owner or a group. Admission is tested separately, first owner DM and then one test group.

## Check the kit locally

On the separate target computer, run the preflight as the intended standard user before installing. It checks common group memberships, file paths and available commands without executing those commands or contacting a gateway.

```sh
python3 -B skills/install-minisamantha/scripts/check_host.py
```

For development, run the synthetic tests from the repository root with Python 3.10 or later.

```sh
python3 -m unittest discover -s tests -v
```

Tests use synthetic identities and temporary directories. They do not call a model, start a gateway, link WhatsApp, install packages, or change your running agent.

With a reviewed Node/OpenClaw pair already installed, optionally run `python3 skills/install-minisamantha/scripts/check_install.py` to validate a disposable scaffold using the real CLI. New profiles keep the gateway token in a protected file referenced by config and explicitly disable personal browser-profile import. See [the local check and its warning explanations](skills/install-minisamantha/references/local-check.md).

An earlier disposable schema/credential check used OpenClaw **2026.10.6** and Node **24.22.1**. Historical 2026.9.8 results are retained as history, **not an installation recommendation**. Validate the actual deployment and complete live acceptance before activation. See [sources and limitations](skills/install-minisamantha/references/sources.md).

Quality refresh, 2026-10-12: the group template now prioritises the current request over history, distinguishes old media from current attachments, and instructs recovery to use the retained original request. The runtime must actually retain that request. New acceptance scenarios cover these failures and strict mentions. Samantha's version-specific runtime hotfixes and broader production permissions are **not** included; prompt improvements alone do not establish those runtime guarantees.

## Public repository hygiene

Publish only this kit, never a generated profile, `.openclaw` directory, conversations, credentials, real participant lists, or the source presentation. `.gitignore` is defense in depth, not a secret scanner. Review the exact files before each publication.

Run the [publication checks](PUBLICATION.md) before pushing: scan the complete fetched Git history, working tree, and commit metadata. CI repeats these checks using a pinned scanner. Never upload scanner findings containing private data as public artifacts. A clean scan is not proof of anonymity or a security audit.

## License

MIT © 2026 Sami Miettinen. See [LICENSE](LICENSE). The license covers this kit's code and documentation. It does not cover the source presentation, OpenClaw, model providers, or other third-party material referenced here.

The source presentation is not distributed. The MIT notice is not evidence of rights to third-party material or names; before adding such material or making endorsement claims, the maintainer must record the appropriate permission. See [publication responsibilities](PUBLICATION.md#rights-and-attribution).

## Suomeksi

MiniSamanthan [asennusohje](skills/install-minisamantha/references/install.md) ja testit käyttävät Node.js-versiota 26.15.1 LTS. Voit ottaa OpenClaw-agentin käyttöön erillisellä Macilla, Linux-koneella tai Windows-tietokoneella WSL2:ssa. Jätä oma työkoneesi erilleen. Anna agentille oma käyttäjätili ja WhatsApp-numero. Tarkista aluksi, että vain omistaja saa vastauksen yksityisviestiin.

- **T1** on omistajan yksityisviesti. MiniSamantha lukee hyväksyttyä työtilaa ja luonnostelee, mutta ei kirjoita tiedostoja, lähetä viestejä eikä julkaise.
- **T2 ja T3** ovat omistajan hyväksymiä ryhmiä. Kokeile ensin yhtä testiryhmää. Jos agentti vastaa ilman suoraa mainintaa, pidä ryhmät suljettuina.
- **T2A** on [paikallinen koe](skills/install-minisamantha/references/t2a.md). Ihminen hyväksyy yhden työvaiheen, esimerkiksi kahden luonnoksen vertailun. Koe näyttää, milloin mallikutsu käynnistyisi ja milloin vastaus lähtisi. Agenttien välinen työnjako WhatsAppissa vaatii erillisen sovittimen ja kokeen oikealla laitteella.
- **T4- ja T5-ryhmille** ei määritetä käyttöoikeuksia. Tarkista estot ennen käyttöönottoa.

[YouTube-lukija](extensions/youtube-reader/README.md) hakee ensin tekstityksen. Se osaa etsiä aihetta tai aikaleimaa myös pitkästä videosta. Paikallinen puheentunnistus on valinnainen ja rajattu omistajan yksityiskeskusteluun.

[Suomenkieliset ääniviestit](skills/whisper-medium-fi/README.md) tunnistaa omalla koneella toimiva Whisper Medium. Vastauksen lukee paikallinen puhesyntetisaattori. Puheesta ei veloiteta minuuttimaksua. Vastauksen laatiminen kuluttaa mallin käyttökiintiötä. Tarkista epäselvät nimet alkuperäisestä äänitteestä.

[Neuvottelija-lukija](extensions/neuvottelija-reader/README.md) hakee vieraita, artikkeleita, jaksoja ja aikaleimattuja puheenvuoroja julkisesta arkistosta. Omistaja voi ottaa sen käyttöön erikseen. Oletusmalli on `--model sol61`, vaihtoehto `--model opus`. Molemmissa päättelytaso on `medium`. Vanha `--model sol` valitsee edelleen GPT-6.2 Solin.

Voit [asentaa MiniSamanthan ChatGPT:n opastuksella](#install-with-chatgpt). Valitse [GPT-6.1 Sol tai Claude Opus 5.5](skills/install-minisamantha/references/subscription.md) vain, jos käyttö OpenClawissa sisältyy kuukausitilaukseesi. Poista maksullinen lisäkäyttö käytöstä. Pidä kirjautumistiedot ja QR-koodit omalla koneella.

Paketissa on asennusohje Claude Codelle ja OpenClawille, WhatsAppin tarkistustyökalu sekä yhdeksän työohjetta. Ohjeiden avulla voit esimerkiksi kokeilla uutta taitoa ja tarkistaa, mitä agentin kannattaa muistaa.

Lue ensin [asennusohje](skills/install-minisamantha/references/install.md). Ota käyttöön ensin pelkkä oma yksityisviesti ja sitten yksi testiryhmä. Jos käsittelet organisaation asiakasdataa, arvioi käyttötapaus ensin [Tekoälyasetus-työkalupakilla](https://github.com/samimiettinen/tekoalyasetus). Suomenkielisiin vastauksiin sopii [Suomen kieli -skill](https://github.com/samimiettinen/suomen-kieli).

Aloituspaketti ei ole tietoturvatuote eikä oikeudellista neuvontaa. Lisenssi on MIT.
