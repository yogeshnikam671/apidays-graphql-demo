import assert from "node:assert/strict";
import test from "node:test";

import { renderProductPage } from "./app.mjs";


test("product page renders the product", async () => {
  const elements = Object.fromEntries(
    ["#name", "#price", "#status", "main"].map((selector) => [
      selector,
      { textContent: "", classList: new Set() },
    ]),
  );
  const document = { querySelector: (selector) => elements[selector] };
  const endpoint = process.env.GRAPHQL_URL ?? "http://localhost:8080/graphql";

  await renderProductPage(endpoint, document);

  assert.equal(elements["#name"].textContent, "Trail Runner");
  assert.equal(elements["#price"].textContent, "$1,299.00");
  assert.equal(elements["#status"].textContent, `Loaded from ${endpoint}`);
  assert(elements.main.classList.has("ready"));
});
