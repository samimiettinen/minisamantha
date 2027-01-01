# Select a monthly-plan model

Choose **one** exact model. **Use GPT-6.1 Sol with a ChatGPT login unless you have a reason not to.** Claude Opus 5.5 is for an operator who has checked on their own Claude account how OpenClaw use is billed: [OpenClaw's Anthropic page](https://docs.openclaw.ai/providers/anthropic) warns that requests treated as third-party use can be charged as extra usage instead of counting towards the plan. Neither model is a fallback for the other. OpenClaw is the gateway. The provider and the owner’s plan determine entitlement and cost.

| Choice | Exact model | Required evidence |
| --- | --- | --- |
| `--model sol61` (default) | `openai/gpt-6.1-sol` | Healthy OpenAI OAuth profile, exact model available to that account, current included ChatGPT/Codex usage |
| `--model opus` | `anthropic/claude-opus-5-5` | Healthy Anthropic subscription OAuth or separately verified Claude Code OAuth setup token, exact model available under the applicable terms |

New selections set [thinkingDefault](https://docs.openclaw.ai/tools/thinking) to `medium`. Start with [GPT-6.1 Sol](https://developers.openai.com/api/docs/models/gpt-6.1-sol) for a generalist using OpenAI. Choose [Opus 5.5](https://docs.openclaw.ai/providers/anthropic) for an eligible Anthropic login. Compare evidence on the [same video](../../../extensions/youtube-reader/README.md#compare-models) before changing providers. Check the actual served model, effort and any session override in a new session. An empty OpenClaw fallback list does not guarantee provider-side routing.

For compatibility, `--model sol` still selects `openai/gpt-6.2-sol`. Existing profiles remain unchanged until reconfigured. Older Sol 6.2 and Opus profiles may omit the effort key. Reapply the intended option on the closed starter to pin medium.

## 1. Check with the account holder

Confirm that **this account, model, third-party client and OpenClaw runtime** are included. Check the provider’s usage and billing screens. Disable extra usage, pay-as-you-go, credit purchases and automatic top-ups. Check organisational metering with the plan administrator. An active subscription, an OAuth login or a listed model alone cannot guarantee zero charges. If coverage is unclear, stop before a model turn. Do not provide an API key or replace the requested model with an alias.

Work under the dedicated standard OS account. Keep the gateway stopped and WhatsApp disabled. Use a fresh named starter profile. Its older GPT-5.6 Sol setting is an inactive compatibility placeholder until selection. Do not launch it as a fallback. Check that the CLI and service have the same clean environment with no API keys, custom endpoints, extra providers, personal CLI credential imports or per-session overrides.

## 2. Sign in locally

Use the operator’s private terminal. Never paste passwords, codes, callback URLs, credentials, auth metadata or QR images into ChatGPT, Claude or a group. Use OpenClaw 2026.12.18 or review a later version against the same checks. For Sol, use the ChatGPT/Codex OAuth flow.

```sh
openclaw --profile minisamantha models auth login --provider openai --agent owner
```

For Opus, use the provider’s supported subscription method. On this release the embedded route can use a Claude Code setup token. Only choose it when the terms permit that exact route. Obtain it with `claude setup-token` privately and enter it only at the official interactive prompt.

```sh
openclaw --profile minisamantha models auth login --provider anthropic --method setup-token --agent owner
```

The CLI represents setup tokens as `token`. The selector rejects them unless the operator also confirms their origin with `--confirm-claude-setup-token`. Never use that flag for an API key, generic pasted token or unknown login. For native OAuth metadata, omit that flag. If only a host Claude CLI runtime is available, keep the Docker sandbox and stop. No copying credential files, `--set-default`, provider shortcuts or credential-bearing command arguments.

Check the same account for every routed agent, using its actual ID instead of `owner` in the chosen login command where needed. Keep the unbound placeholder uncredentialed. Verify one healthy profile per routed agent with the same profile ID. Review proposed provider changes before accepting them. Extra provider definitions or an unexpected scaffold change require separate review.

## 3. Preview and apply

From the repository root, run **one** preview. Without `--model` or `--voice`, the helper selects `sol61`. The default skips no login, catalogue or billing check. For an Opus OAuth setup token, add the origin confirmation described above to both preview and apply.

```sh
python3 -B skills/install-minisamantha/scripts/configure.py --model sol61
```

```sh
python3 -B skills/install-minisamantha/scripts/configure.py --model opus --confirm-claude-setup-token
```

The helper checks the closed starter, temporary configuration, agent-specific `models status` and a fresh `models list --all --refresh` for the chosen provider. It does not probe inference. Refresh may contact the provider, refresh credentials and cache inventory. A missing fresh outcome, ambiguous auth, API key, expired login, missing model, fallback or different profile blocks the write. A dry run does not change the active config.

Only after the operator confirms included usage and disabled overages, repeat the chosen preview command with `--apply --confirm-monthly-only`. For example, for Sol use

```sh
python3 -B skills/install-minisamantha/scripts/configure.py --model sol61 --apply --confirm-monthly-only
```

The helper pins the verified profile order, OpenClaw runtime, primary and utility model for defaults and all agent entries, with an empty fallback list. It keeps a private rollback copy and leaves the gateway stopped. Review `openclaw --profile minisamantha config validate --json` and `openclaw --profile minisamantha models status --agent owner --json` privately. Continue with the [no-delivery check](install.md) only after confirming coverage. Check provider usage after that single turn. At a limit, stop and wait for renewal. Never add a paid fallback. Recheck after a login, plan, runtime or version change.

For rollback stop the gateway, restore the printed `before-options-*.json` to `~/.openclaw-minisamantha/openclaw.json` with permissions 600 and revalidate the closed policy. The backup covers configuration only. A provider login or usage already incurred is separate.

[OpenClaw model inspection](https://docs.openclaw.ai/cli/models) · [OpenAI model access](https://docs.openclaw.ai/providers/openai/models) · [ChatGPT usage](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan) · [Anthropic subscription routes](https://docs.openclaw.ai/providers/anthropic)
