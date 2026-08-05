# A Mock Is a Promise: Making GraphQL Mocks Enforceable

## Before the talk

Start in `~/project/apidays-graphql-demo`.

Reset `service/app.py` to the deliberately broken mapping:

```python
return {"amount": downstream.get("amount"), "currency": downstream.get("currencyCode")}
```

Open four terminals in the project root:

- T1 — contract-backed mocks
- T2 — frontend server
- T3 — real GraphQL service
- T4 — frontend and contract tests

Open these files in the editor:

- `contracts/catalog.graphqls`
- `contracts/catalog_examples/product.yaml`
- `contracts/pricing.yaml`
- `service/app.py`
- `.github/workflows/contracts.yml`

Keep browser ready, but do not load the frontend yet.

---

## 00:00–02:30 — A mock solves one problem and creates another

[Show title slide: **A Mock Is a Promise**.]

Let us begin with a familiar situation.

The frontend team is ready to build a product page. The GraphQL schema has been agreed, but the GraphQL service is not ready yet. Maybe the resolver is still being implemented. Maybe one of its backend dependencies is not available. The reason does not matter much to the frontend team. They are blocked.

So we give them a mock.

They build against it. Their page works. Their tests pass. For the next two weeks, everybody is happy.

Then the real GraphQL service becomes available, the frontend switches from the mock to the real endpoint, and the page breaks.

At that point, it is tempting to say that the mock was wrong. But I think there is a more useful way to look at it.

A mock is a promise.

It says: build against this today, and the real service will behave sufficiently like this later.

The mock solved the availability problem. It allowed the frontend team to start early. But unless we verify the real provider against the same promise, we have created a credibility problem.

[Show slide with two questions.]

The two questions are different:

1. Can the consumer work before the provider exists?
2. When the provider does exist, can it prove that it fulfils the promise made by the mock?

Most mocking workflows answer the first question. Today I want to concentrate on the second one.

---

## 02:30–04:30 — Make the promise executable

[Show slide with this flow.]

```text
Before implementation
GraphQL contract → mock → consumer builds against the promise

After implementation
Same contract → test → provider proves the promise
```

The important part is not that we can run a mock. Many tools can run a mock.

The important part is that the mock and the provider verification come from the same contract.

If somebody independently writes a mock and independently writes provider tests, those two things can drift. The mock may continue telling the frontend one story while the provider tests verify another story.

One quick disclosure before I start the demo: I work on Specmatic, and I will use it today to make this workflow concrete. But the requirement itself is tool-independent. The mock and the provider verification must derive from the same contract.

Here, we will use a GraphQL SDL and an example as the shared contract. Before the GraphQL service exists, that contract will drive a standalone mock. Once the service exists, the same contract will drive verification of the real provider.

So the idea is not “look, a mock runs” and then “look, a test runs.”

The idea is that consumer enablement and provider accountability are two halves of the same workflow.

Mocks move feedback left. Provider verification prevents that left-shifted feedback from becoming fiction.

---

## 04:30–07:00 — Show exactly what is being promised

[Switch to editor. Show `contracts/catalog.graphqls`.]

This is the public GraphQL contract for the demo.

```graphql
type Money {
  amount: Float!
  currency: String!
}

type Product {
  id: ID!
  name: String!
  price: Money!
}

type Query {
  product(id: ID!): Product!
}
```

There is one root field: `product`. It returns an ID, a name, and a price.

The non-null markers matter. We are not merely saying that an `amount` field exists somewhere in the schema. We are promising that for this path, the provider will return a product, a price, an amount, and a currency.

Now let us make the operation concrete.

[Show `contracts/catalog_examples/product.yaml`.]

```yaml
request:
  body: |
    query ProductPage {
      product(id: "P100") {
        id
        name
        price {
          amount
          currency
        }
      }
    }
response:
  id: P100
  name: Trail Runner
  price:
    amount: 1299.0
    currency: USD
```

This example gives us a real operation to use throughout the talk and deterministic mock data for the frontend.

The client asks for product `P100`. It expects a `Trail Runner` with a price.

We will not change this query during the demo. We will not change the GraphQL SDL either.

---

## 07:00–10:30 — Let the consumer build against the promise

At this point, imagine that the GraphQL application has not been implemented. There is no resolver to run and no GraphQL server waiting somewhere in a shared environment.

The frontend should still be able to make progress because the public contract already exists.

[In T1, start the GraphQL mock.]

```bash
docker run --rm -it --network host -v "$PWD:/usr/src/app" \
  specmatic/enterprise:latest \
  mock contracts/catalog.graphqls --port 8080
```

This command starts a standalone GraphQL endpoint directly from `catalog.graphqls`. The mock runner also finds the example beside the contract and uses it for the product operation.

There is no GraphQL application running here. There is no pricing service running either.

[In T2, serve the frontend.]

```bash
python3 -m http.server 3000 --directory frontend
```

[Open browser at `http://localhost:3000`.]

The page loads `Trail Runner` with a price of `$1,299.00`.

This is a small frontend because the UI is not the point of the demo. What matters is that it is making a real HTTP GraphQL request to a standalone mock generated from the shared contract.

The frontend team can now build its loading state, formatting, layout, and client-side behaviour without waiting for the provider.

Let us also see what its CI would do.

[In T4, run the frontend test.]

```bash
node --test frontend/app.test.mjs
```

We get one passing test.

So far, the mock has done its normal job. It has removed waiting.

But nothing we have done so far proves that the real GraphQL implementation will honour this contract. A green consumer test against a mock proves that the consumer understands the promise. It does not prove that the provider keeps it.

That distinction is the centre of this talk.

---

## 10:30–13:30 — Replace the mock with the real provider

Now the GraphQL team implements the service.

[Show architecture slide.]

```text
Frontend → Catalogue GraphQL API → price resolver → Pricing REST API
```

The catalogue service owns the public GraphQL model, but it gets the price from a REST pricing service.

For this demo, I do not need the real pricing service or a shared test environment. I want to test the real GraphQL execution and the real resolver while keeping its dependency deterministic.

So I will run the pricing API from its OpenAPI contract.

[Show `contracts/pricing.yaml`. Point at the response fields only.]

```yaml
required: [value, currencyCode]
properties:
  value:
    type: number
  currencyCode:
    type: string
```

The pricing contract returns `value` and `currencyCode`.

The pricing API is stable. The GraphQL implementation simply needs to translate this REST representation into the public GraphQL `Money` representation.

That translation is ordinary resolver code, which means it can contain an ordinary implementation mistake.

[In T1, stop the GraphQL mock with `Ctrl-C`. Then start the OpenAPI-backed pricing mock.]

```bash
docker run --rm -it --network host -v "$PWD:/usr/src/app" \
  specmatic/enterprise:latest \
  mock contracts/pricing.yaml --examples contracts/pricing_examples --port 9001
```

Only the dependency is mocked now. The GraphQL application we start next is real.

[In T3, start the GraphQL service.]

```bash
.venv/bin/python service/app.py
```

The service is running on port 8080. Its price resolver makes a real HTTP call to the pricing mock on port 9001.

---

## 13:30–16:30 — The mock kept its promise; the provider did not

Now I will point the same frontend at the real GraphQL endpoint.

[Refresh browser at `http://localhost:3000`.]

The product does not load.

Instead, we get:

```text
HTTP 200
GraphQL error: Cannot return null for non-nullable field Money.amount.
Path: product.price.amount
```

Nothing changed in the frontend query. Nothing changed in the SDL. Nothing changed in the pricing contract.

The mock gave the consumer a valid product. The real provider failed to fulfil the same public operation.

We can see both layers here. The HTTP request succeeded with 200. GraphQL execution did not. For a GraphQL-aware audience, that combination is not surprising. The useful diagnostic is the GraphQL error and its path.

The path ends at `product.price.amount`. Because `amount` is non-null, that null propagates through `Money`, then through non-null `price`, then through non-null `product`. The result is unusable top-level data.

It is an implementation defect in the adapter between two valid contracts.

The defect can be caused due to various causes. Maybe a refactor, maybe someone used a generated DTO which was not really right, maybe someone used an older internal model. The reasons can be numerous.
Here, I have made the mistake visually obvious so that we can diagnose it in a few minutes.

Now the real question: where should this be discovered?

If the first verification happens when the frontend switches to the real service in a shared environment, the mock helped us start early but allowed us to fail late.

We need the provider to prove the promise before release.

---

## 16:30–19:30 — Make the promise enforceable

[In T4, run the GraphQL contract test.]

```bash
docker run --rm --network host \
  -v "$PWD:/usr/src/app" \
  specmatic/enterprise:latest \
  test --host localhost --port 8080
```

The contract-test runner reads `specmatic.yaml`, loads the same GraphQL SDL and example, and sends that operation to the real service.

[Point to the raw response first.]

The response is HTTP 200, but `data` is null. We have the non-null error and the exact path: `product`, `price`, `amount`.

[Point to final counts: one test, zero successes, one failure. Do not discuss the secondary `Cannot query for fields...` diagnostic printed by this image.]

The process exits with a non-zero status. That makes this usable as a release gate, not merely as an interesting report somebody may or may not read.

Let us inspect the resolver.

[Show `service/app.py`, lines around the `price` resolver.]

```python
with urlopen(f"{pricing_url}/prices/{product['id']}") as response:
    downstream = json.load(response)

return {"amount": downstream.get("amount"), "currency": downstream.get("currencyCode")}
```

The pricing contract returns `value`, but the resolver reads `amount`. It gives GraphQL `None`, and GraphQL correctly rejects that value for `Money.amount!`.

The fix belongs in the adapter. We should not rename the public GraphQL field because of an internal REST representation.

[Change only `downstream.get("amount")` to `downstream.get("value")`. Save.]

```python
return {"amount": downstream.get("value"), "currency": downstream.get("currencyCode")}
```

[In T3, stop the GraphQL app with `Ctrl-C`, then restart it.]

```bash
.venv/bin/python service/app.py
```

[In T4, rerun the same contract-test command.]

```bash
docker run --rm --network host \
  -v "$PWD:/usr/src/app" \
  specmatic/enterprise:latest \
  test --host localhost --port 8080
```

Now we get one test and one success.

[Refresh browser.]

The same frontend now loads the same product from the real provider.

The frontend query did not change. The GraphQL contract did not change. The pricing contract did not change. We fixed the provider implementation and proved that it could fulfil the public GraphQL promise.

---

## 19:30–22:30 — Put both halves into CI

The useful part of this workflow is not running these commands manually on a laptop. It is connecting the two halves in CI.

[Show CI lifecycle slide.]

```text
Shared GraphQL contract
        │
        ├── Consumer CI
        │     └── GraphQL mock → frontend tests
        │
        └── Provider CI
              ├── OpenAPI dependency mock
              ├── Real GraphQL application
              └── GraphQL contract tests
                         ↓
                   Release decision
```

On the consumer side, CI starts the GraphQL mock from the contract and runs frontend tests against it.

On the provider side, CI starts contracted dependencies, starts the real GraphQL application, and verifies it using the same GraphQL contract.

[Show `.github/workflows/contracts.yml`.]

This file makes that flow concrete.

[Point to the `consumer` job.]

The consumer job starts the SDL-backed GraphQL mock and runs the frontend test.

[Point to the `provider` job.]

The provider job starts the pricing dependency from OpenAPI, starts the real GraphQL service, and runs the GraphQL contract test as a release check.

In this small project, both jobs use the same checked-out repository commit. In a distributed setup, the equivalent is for both pipelines to resolve and record the same immutable contract revision from a contract repository.

Do not let one job silently use “whatever latest means right now” while the other uses a different revision. The identity of the promise matters as much as the contract itself.

This closes the loop.

The frontend is allowed to trust the mock because provider CI is required to prove the same public contract before release.

---

## 22:30–24:00 — What this proves, and what it does not

I want to be precise about the boundary of this technique.

This check catches things such as missing fields, wrong field mappings that produce invalid values, nullability violations, unexpected GraphQL errors, and response shapes that do not conform to the SDL.

It does not prove every business rule.

For example, this contract check is not proving that `1299` is the correct commercial price for this product. That belongs in business-rule or domain tests. It is proving that this operation can be executed by the real provider and that the result fulfils the GraphQL contract.

This does not replace resolver unit tests, end-to-end tests, performance tests or production observability.

Its job is narrower: keep the early environment offered to consumers connected to what the provider is later required to deliver.

The example also matters because we can set up a meaningful operation and give the mock deterministic consumer-facing data.

---

## 24:00–25:00 — Closing

We began with a frontend team that was blocked because its GraphQL provider did not exist yet.

The SDL-backed mock removed that wait. But the mock alone was not enough. It gave the consumer a promise without making the provider accountable for it.

Then we used the same GraphQL contract to test the real service. The test exercised real GraphQL execution, a real resolver, and a real outbound HTTP call against a dependency represented by its OpenAPI contract. It found an ordinary implementation defect before release.

That is the idea I want you to take away:

> A mock is a promise. Contract testing makes that promise enforceable.

Mocking and contract testing are not two disconnected features. One enables the consumer before the provider exists. The other makes sure that early confidence does not become fiction once the provider arrives.

Never give consumers a mock unless provider CI is required to prove the same promise.

---

## After the talk or rehearsal

Restore the deliberate bug in `service/app.py`:

```python
return {"amount": downstream.get("amount"), "currency": downstream.get("currencyCode")}
```

Stop T1, T2, and T3 with `Ctrl-C`.
