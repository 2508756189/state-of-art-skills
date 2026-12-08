---
name: grok-api-quickstart
description: Call the xAI Responses API with a current Grok model, including structured JSON output. Use when the user wants to send a prompt to Grok, set XAI_API_KEY, or return JSON that matches a schema.
license: MIT
metadata:
  author: 2508756189
  short-description: Responses API quickstart for Grok
---

# Grok API quickstart

Original skill for this repository (MIT). The request shapes below match the xAI docs checked on 2026-12-06:

- https://docs.x.ai/developers/grok-4-7
- https://docs.x.ai/developers/rest-api-reference/inference/responses
- https://docs.x.ai/developers/model-capabilities/text/structured-outputs

If a field disagrees with those pages, follow the docs.

## When to use

Use this skill when the user asks to call Grok from code, choose a request body, or get JSON that matches a schema. For Grok Build plugin layout, use `grok-build-skill-author` instead. Do not invent parameters for the image, video, or voice APIs; link the user to the matching page under https://docs.x.ai.

## Credentials

Read the key from the environment variable `XAI_API_KEY`. Do not hard-code a key, do not commit one, and do not print it. A missing key is a setup error. Do not answer as if a model call succeeded.

## Minimal request

`POST https://api.x.ai/v1/responses`

Headers: `Authorization: Bearer $XAI_API_KEY` and `Content-Type: application/json`.

The docs' minimal body is `{"model": "grok-4.7", "input": "Your prompt"}`. `input` is required. `grok-4.7` is the model id in the current Grok 4.7 guide; confirm the id on that page before assuming it has not changed.

The OpenAI SDK uses the same API:

```python
import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ["XAI_API_KEY"],
    base_url="https://api.x.ai/v1",
)
response = client.responses.create(model="grok-4.7", input="Your prompt")
```

The same call with curl, from the Responses reference:

```bash
curl -s https://api.x.ai/v1/responses \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $XAI_API_KEY" \
  -d '{"model":"grok-4.7","input":"Your prompt"}'
```

## Read the text

A completed HTTP body has `status: "completed"` and an `output` array. Assistant text is `output[].type == "message"`, then `content[]` items with `type: "output_text"` and a `text` string. The published response example does not require a top-level `output_text` field. The Python SDK also exposes `response.output_text`. Do not parse text when `status` is `incomplete` or `in_progress`.

## Structured output

Set `text.format` to a JSON schema. `additionalProperties` defaults to false for objects that declare `properties`. A request the docs show:

```json
{
  "model": "grok-4.7",
  "input": "Extract name and age from: Ada is 36.",
  "text": {
    "format": {
      "type": "json_schema",
      "name": "person",
      "strict": true,
      "schema": {
        "type": "object",
        "properties": {
          "name": { "type": "string" },
          "age": { "type": "integer" }
        },
        "required": ["name", "age"],
        "additionalProperties": false
      }
    }
  }
}
```

Schemas the docs reject with HTTP 400:

- `enum`, `anyOf`, `oneOf`, or `allOf` with zero entries
- `items` as an array (use `prefixItems` for tuples)
- a `pattern` with backreferences, Unicode property escapes, or word boundaries

Parse the output text as JSON. A schema match is not a reason to skip checking values the user will act on.

Function tools are a `tools` array on the same Responses request. The docs say tool-call arguments follow the tool's JSON schema. Point at the function-calling guide instead of guessing a payload.

## Safety

- Send only content the user is allowed to upload.
- Set `"store": false` when the prompt contains private source or customer data. The Responses reference defines `store` as whether the input and the response are kept for later retrieval.
- Do not log the bearer token.
