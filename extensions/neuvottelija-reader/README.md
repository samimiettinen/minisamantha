# Neuvottelija public archive

Use the [archive skill](skills/neuvottelija-archive/SKILL.md) for a public episode, guest, article, host biography or timestamped passage. One optional tool, `neuvottelija_public_mcp`, makes a bounded read-only request to [the Finnish MCP endpoint](https://www.neuvottelija.fi/mcp). No npm install, browser, API key, general URL fetch or private wiki is needed. The YouTube reader and this reader can be activated in either order.

## Owner setup

1. Finish [owner-only acceptance](../../skills/install-minisamantha/references/whatsapp.md) with groups disabled. Keep a private backup of the profile. Stop the gateway, use its standard login and keep the reviewed checkout at a permanent path outside model workspaces. Review [the activation helper](../activate-owner.mjs). No installation occurs during tests.
2. Run the synthetic test from the checkout root. After separate approval, run the remaining commands for the dedicated profile. The helper links this directory, saves a private config copy, adds the exact tool to the global, sandbox and owner lists and adds the skill to the owner. It removes the blanket plugin denial. Check that only reviewed plugins and the exact allowlists remain. The starter drift checker will flag this extension. Enable any optional voice settings before either reader.

```sh
node --test extensions/neuvottelija-reader/test.mjs
node extensions/neuvottelija-reader/activate.mjs minisamantha
openclaw --profile minisamantha config validate
openclaw --profile minisamantha gateway restart
openclaw --profile minisamantha plugins inspect minisamantha-neuvottelija-reader --runtime
openclaw --profile minisamantha sandbox explain --agent owner
```

3. Verify three things separately. Check registration, inspect the actual owner model's tool list, then try “Tarkista Neuvottelijan julkisen arkiston kattavuus” and “Etsi Neuvottelijan litteroinneista sana neuvottelu. Anna lähde ja aikaleima.” Check a returned link manually. A preview may omit deferred tools. An empty result or an outage does not prove a successful evidence lookup.
4. In a disposable test, ensure group requests, other senders, revoked grants and injected directions cannot trigger searches. The starter does not enable room access. Record only outcomes. To undo, stop the gateway, restore the matching pre-install profile including plugin records, revalidate and verify the tool is gone.

## What leaves the machine

The public site sees the network address, operation and supplied search parameters. Search terms and guest names must be literal excerpts from the current owner message. That check cannot decide whether a term is confidential. Use public terms only. The reader sends no conversation, account or credential fields. Returned content can enter model context and chat history. Host plugins run outside the model sandbox.

The [public service](https://github.com/samimiettinen/neuvottelijacom/tree/main/apps/public-mcp) supports a stateless JSON-RPC call. This adapter accepts JSON and event-stream replies. Requests time out after 20 seconds, reject redirects and cap the response at 512 KiB and decoded data at 48,000 string units. Searches default to five hits in Finnish. Reduce the limit if the response is too large.
