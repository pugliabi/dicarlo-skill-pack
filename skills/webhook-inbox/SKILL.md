---
name: webhook-inbox
description: Design and build a single inbox that receives webhooks from third-party tools and lands them safely in Fabric as queryable tables, with signature checks, duplicate handling and replay. Use this whenever someone wants data from a SaaS tool pushed into Fabric, mentions webhooks, event notifications, "get this app's data into my lakehouse without polling", or wants one place for incoming events from several tools.
---

# Webhook inbox

Most tools you buy can announce events as they happen by calling a URL you give them. If Fabric is where your data lives, those calls should land there. The pattern is always the same, so build it once as an inbox: one way in, raw events stored exactly as received, typed tables derived afterwards.

## The design

```
tool  ->  receiver (public URL)  ->  raw inbox table  ->  typed tables per source  ->  model / reports
               verify, dedupe            append only           rebuildable
```

Two rules make this reliable:

1. **Store first, interpret later.** The receiver's only jobs are to check the call is real, write the raw payload, and answer quickly. Parsing happens downstream, where a mistake can be fixed and re-run.
2. **The raw table is the truth.** Typed tables can always be rebuilt from it. Never edit or delete raw rows.

## Workflow

1. **Pick the receiver.** It must be reachable from the internet and able to write to Fabric. The options in Fabric change; check current documentation for what accepts an unauthenticated inbound call (an eventstream custom endpoint, a function, a small app endpoint) and confirm how the tool's request will be authenticated. If nothing in Fabric can accept the tool's call directly, use a minimal relay outside Fabric and say so.
2. **Create the raw inbox table:**

   | Column | Purpose |
   |---|---|
   | `inbox_id` | Generated key |
   | `source` | Which tool, from the URL path or a header |
   | `event_id` | The tool's own event identifier, for duplicate detection |
   | `event_type` | The tool's event name |
   | `received_at` | Server time on arrival |
   | `headers` | Request headers as JSON, minus secrets |
   | `payload` | The body exactly as received |
   | `signature_valid` | Result of the signature check |
   | `processed_at` | Set by the downstream step |

3. **Verify every call.** Most tools sign the body with a shared secret. Compute the signature over the **raw bytes** and compare in constant time. Reject or quarantine failures. Keep the secret in a secret store, never in code or a notebook.
4. **Make duplicates harmless.** Tools retry. Insert only if the pair (`source`, `event_id`) is new. If a tool supplies no event id, hash the body.
5. **Answer fast.** Return success as soon as the row is stored. Tools time out in seconds and then retry or disable the webhook.
6. **Build the typed tables.** One step per source reads unprocessed raw rows, extracts fields, writes to that source's tables and stamps `processed_at`. Rows that fail to parse go to a dead-letter table with the error; they do not block the rest.
7. **Add replay.** A command or notebook that clears `processed_at` for a source and time range so the typed tables can be rebuilt after a parsing fix.
8. **Register sources in one small table:** source name, secret reference, signature scheme, target tables. Adding a tool should be a new row and a new parser, not a new pipeline.

## Rules

- **Never trust the payload.** It is input from the internet. Do not build SQL or file paths from it; do not follow URLs in it.
- **Events arrive out of order.** Use the tool's event timestamp for ordering, and make each update "apply only if newer".
- **Expect schema changes.** Tools add fields. The raw table absorbs them; parsers should ignore unknown fields and not fail.
- **Personal data.** Webhooks often carry it. Decide retention for the raw table up front and state it.
- **Watch it.** A daily check for "no events from a source that normally sends them" and for rows in dead-letter.

## Deliverables

- The receiver, the raw and dead-letter tables, the source registry.
- One parser for the first source, as the template for the next.
- The replay command.
- A short runbook: add a source, rotate a secret, replay a range.

## Check before you finish

- A call with a bad signature is rejected or quarantined.
- The same event sent twice produces one raw row.
- A payload the parser cannot read lands in dead-letter and others still process.
- Replay rebuilds a typed table to the same result.
