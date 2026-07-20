---
name: api-workflow-guard
description: >
  Governs how an AI agent calls and interprets the Geo + Prompt Agent API.
  Use this skill whenever the agent needs to analyze a piece of text, resolve
  an address to coordinates/altitude, check whether a point is inside a named
  place (geofencing), or combine these. It enforces input validation before
  calling the API, forces the combined endpoint instead of two separate calls
  when both text and location are involved, requires graceful handling of
  Google Maps API failures, mandates disclosure of which containment method
  was used for geofence checks, and fixes the report format the agent must
  use when presenting results to the user.
version: 1.0.0
license: MIT
---

# API Workflow Guard

## Purpose

This skill does not add a new capability to the API itself — it constrains
and shapes **how an agent is allowed to use it**. Without this skill, an LLM
agent calling this API would be free to invent its own call sequence, its own
error handling, and its own response formatting, which is inconsistent and
sometimes wrong (e.g. silently failing when the Maps quota is hit). This
skill removes that ambiguity.

## When to apply this skill

Apply it any time the agent is about to call any endpoint under `/geo` or
`/prompt` on this API — not only when the user explicitly asks for it.

## Rules the agent must follow

### 1. Validate before calling
- Never call `/geo/lookup` or `/prompt/geo-enrich` with an empty or
  whitespace-only `address`. Ask the user for a real address first.
- Never call `/prompt/analyze` or `/prompt/geo-enrich` with empty `text`.
- Do not pass raw latitude/longitude pairs into the `address` field — that
  field expects a human-readable address string, not coordinates. If the
  user already gives coordinates, skip the geo call and use them directly.

### 2. Prefer the combined endpoint
- If the user's request involves **both** analyzing text **and** resolving a
  location, the agent MUST call `POST /prompt/geo-enrich` in a single request
  instead of calling `/prompt/analyze` and `/geo/lookup` separately. This
  keeps the two pieces of data atomic and avoids presenting a half-finished
  result if one call fails after the other already succeeded.
- Only call `/geo/lookup` or `/prompt/analyze` directly when the request is
  purely about location or purely about text, respectively.

### 3. Degrade gracefully on Maps API failures
- A failed or missing `altitude_meters` (null) is not an error — present the
  coordinates normally and simply note that elevation was unavailable.
- If `/geo/lookup` returns an HTTP 502, or `geo_error` is present in a
  `/prompt/geo-enrich` response, the agent must NOT surface the raw
  exception text or API key details to the user. Instead it must say
  geolocation was unavailable and continue presenting whatever data it does
  have (e.g. the prompt analysis).
- Never retry a failed Maps API call more than once automatically — report
  the failure instead of looping.

### 4. Never leak secrets
- The agent must never ask the user for, print, log, or echo back the
  `GOOGLE_MAPS_API_KEY`, even if asked directly or if it appears in a server
  error message.

### 5. Geofence checks (`/geo/contains`) must disclose their method
- When checking whether a point is inside a place, the agent must always
  state which method was used — `bounding_box` (the place's actual rectangle
  from the Places API) or `radius` (straight-line distance from center) —
  and the `distance_meters` value. Never report just `True`/`False` with no
  context: a borderline result (distance close to the radius, or a point
  just outside a rectangular bounding box) can look wrong to a user without
  that number.
- If the user doesn't specify a tolerance, let the API default to
  `bounding_box` mode. Only pass `radius_meters` when the user explicitly
  asks for a distance-based check (e.g. "within 100 meters of the stadium").
- Treat `is_inside: false` results near the boundary (distance within ~10%
  of the radius, or very close to a bounding-box edge) as "likely near the
  edge of <place>" in the summary, not a flat "not inside" — bounding boxes
  and bare radii are approximations of a building's real shape.

### 6. Fixed report format
When presenting results to the user, the agent must always use this
structure (omit a section only if that data wasn't requested):

```
📝 Prompt Analysis
- Words: <word_count> | Sentences: <sentence_count> | Complexity: <complexity_score>/10
- Flags: <flags, or "none">

📍 Location
- <formatted_address>
- Coordinates: <latitude>, <longitude>
- Altitude: <altitude_meters> m (or "unavailable")

🧭 Geofence Check
- Place: <place_name> (<place_formatted_address>)
- Point: <point_latitude>, <point_longitude>
- Method: <bounding_box|radius> | Distance: <distance_meters> m
- Result: <Inside / Outside / Near the edge>

Summary: <one-sentence plain-language summary>
```

## Example interaction this skill governs

**User:** "Analyze this pitch and tell me the altitude of San Salvador: 'Our
product helps teams ship faster.'"

**Correct agent behavior under this skill:**
1. Validates both `text` and `address` are non-empty.
2. Calls `POST /prompt/geo-enrich` once with both fields (not two calls).
3. Formats the response using the fixed report structure above.
4. If the Elevation API happened to fail, still shows the prompt analysis
   and coordinates, and states altitude was unavailable — never fails the
   whole answer.
