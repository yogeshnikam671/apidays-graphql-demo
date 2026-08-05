# Private demo guide

This is an operator guide, not presentation narration.

## Preflight

```bash
cd ~/project/apidays-graphql-demo
docker info >/dev/null
docker image inspect specmatic/enterprise:latest >/dev/null
test -x .venv/bin/python
node --version
```

Reset `service/app.py` to the deliberately broken mapping:

```python
return {"amount": downstream.get("amount"), "currency": downstream.get("currencyCode")}
```

Open four terminals in project root:

- T1: Specmatic mock
- T2: frontend web server
- T3: real GraphQL service
- T4: checks and contract tests

## Stage 1 — Show the executable promise

Show these two files in editor:

1. `contracts/catalog.graphqls`: public types and nullability.
2. `contracts/catalog_examples/product.yaml`: real operation and example response.

T1 — start GraphQL mock:

```bash
docker run --rm -it --network host -v "$PWD:/usr/src/app" \
  specmatic/enterprise:latest \
  mock contracts/catalog.graphqls --port 8080
```

T2 — serve frontend:

```bash
python3 -m http.server 3000 --directory frontend
```

Browser — open:

```text
http://localhost:3000
```

Expected: `Trail Runner`, `$1,299.00`, and `Loaded from http://localhost:8080/graphql`.

T4 — prove actual frontend data function works against mock:

```bash
node --test frontend/app.test.mjs
```

Expected: one passing test.

## Stage 2 — Replace promise with implementation

Stop T1 using Ctrl-C. Do not stop frontend server.

Show `contracts/pricing.yaml`. Point at stable REST response fields `value` and
`currencyCode`. No backend contract changes during this story.

T1 — start OpenAPI-backed pricing mock:

```bash
docker run --rm -it --network host -v "$PWD:/usr/src/app" \
  specmatic/enterprise:latest \
  mock contracts/pricing.yaml --examples contracts/pricing_examples --port 9001
```

T3 — start real GraphQL provider:

```bash
.venv/bin/python service/app.py
```

Browser — refresh:

```text
http://localhost:3000
```

Expected error includes:

```text
HTTP 200
GraphQL error: Cannot return null for non-nullable field Money.amount.
Path: product.price.amount
```

The frontend query is valid. Both contracts are stable. Real resolver reads
`amount`, but pricing contract returns `value`.

## Stage 3 — Make the promise enforceable

T4 — test real provider from same GraphQL contract:

```bash
docker run --rm --network host \
  -v "$PWD:/usr/src/app" \
  specmatic/enterprise:latest \
  test --host localhost --port 8080
```

Expected: non-zero exit and failure at `product.price.amount`.

With Enterprise v1.23.0, the raw response clearly shows the useful GraphQL
error and path first. Its final summary may also print a secondary
`Cannot query for fields...` diagnostic. Keep audience attention on the raw
response; that is the provider behaviour the test rejected.

Editor — in `service/app.py`, change only:

```python
downstream.get("amount")
```

to:

```python
downstream.get("value")
```

Restart T3. Rerun contract test in T4. Expected: pass.

Refresh browser. Expected: same product previously supplied by mock now comes
from real provider.

## Stage 4 — Show CI gate

Open `.github/workflows/contracts.yml`.

Point out:

- Consumer job runs frontend check against GraphQL contract mock.
- Provider job runs real GraphQL service against OpenAPI dependency mock.
- Provider job verifies real service from same checked-out GraphQL contract.
- Both jobs use one repository revision: mock promise and provider proof cannot drift.

Do not run GitHub Actions live. File makes pipeline concrete without spending demo time on CI logs.

## Reset after rehearsal

Restore broken mapping in `service/app.py`, then stop ports 3000, 8080, and
9001 with Ctrl-C in their owning terminals.

## Recovery

- Port check: `lsof -nP -iTCP:3000 -iTCP:8080 -iTCP:9001 -sTCP:LISTEN`
- Missing environment: repeat README one-time setup.
- Browser cached old endpoint: open exact URL again or hard-refresh.
- Mock gives unexpected data: confirm `contracts/catalog_examples/product.yaml` exists.
- Short on time: skip frontend Node test; keep mock → real failure → test → fix → pass.
