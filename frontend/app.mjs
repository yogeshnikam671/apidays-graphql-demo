export const query = `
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
`;

export async function loadProduct(endpoint) {
  const response = await fetch(endpoint, {
    method: "POST",
    body: JSON.stringify({ operationName: "ProductPage", query }),
  });
  const result = await response.json();

  if (result.errors?.length) {
    const details = result.errors.map(({ message, path }) => [
      `GraphQL error: ${message}`,
      path?.length ? `Path: ${path.join(".")}` : null,
    ].filter(Boolean).join("\n")).join("\n");
    throw new Error(`HTTP ${response.status}\n${details}`);
  }

  return result.data.product;
}

export async function renderProductPage(endpoint, root = document) {
  const status = root.querySelector("#status");

  try {
    const product = await loadProduct(endpoint);
    root.querySelector("#name").textContent = product.name;
    root.querySelector("#price").textContent = new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: product.price.currency,
    }).format(product.price.amount);
    status.textContent = `Loaded from ${endpoint}`;
    root.querySelector("main").classList.add("ready");
  } catch (error) {
    status.textContent = error.message;
    status.classList.add("error");
  }
}

if (typeof document !== "undefined") {
  renderProductPage("http://localhost:8080/graphql");
}
