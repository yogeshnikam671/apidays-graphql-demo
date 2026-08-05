import json
import os
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

from graphql import build_schema, graphql_sync


root = Path(__file__).resolve().parents[1]
schema = build_schema((root / "contracts/catalog.graphqls").read_text())
pricing_url = os.getenv("PRICING_URL", "http://localhost:9001")


def product(_source, _info, id):
    return {"id": id, "name": "Trail Runner"}


def price(product, _info):
    with urlopen(f"{pricing_url}/prices/{product['id']}") as response:
        downstream = json.load(response)

    return {
        "amount": downstream.get("amount"),
        "currency": downstream.get("currencyCode")
    }


schema.get_type("Query").fields["product"].resolve = product
schema.get_type("Product").fields["price"].resolve = price


class GraphQLHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(204)
        self.cors_headers()
        self.end_headers()

    def do_POST(self):
        if self.path != "/graphql":
            self.send_error(404)
            return

        size = int(self.headers.get("content-length", 0))
        request = json.loads(self.rfile.read(size))
        print("\n--- GraphQL request ---")
        print(f"Operation: {request.get('operationName') or '<anonymous>'}")
        print(request["query"].strip())
        if request.get("variables"):
            print(f"Variables: {json.dumps(request['variables'], indent=2)}")

        result = graphql_sync(
            schema,
            request["query"],
            variable_values=request.get("variables"),
            operation_name=request.get("operationName"),
        )
        body = {"data": result.data}
        if result.errors:
            body["errors"] = [error.formatted for error in result.errors]

        print("\n--- GraphQL response — HTTP 200 ---")
        print(json.dumps(body, indent=2), flush=True)

        encoded = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(encoded)))
        self.cors_headers()
        self.end_headers()
        self.wfile.write(encoded)

    def cors_headers(self):
        self.send_header("access-control-allow-origin", "*")
        self.send_header("access-control-allow-methods", "POST, OPTIONS")
        self.send_header("access-control-allow-headers", "content-type")

    def log_message(self, format, *args):
        print(f"GraphQL {self.address_string()} {format % args}")


class DualStackHTTPServer(ThreadingHTTPServer):
    address_family = socket.AF_INET6

    def server_bind(self):
        self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8080"))
    print(f"GraphQL API: http://localhost:{port}/graphql")
    print(f"Pricing API: {pricing_url}")
    DualStackHTTPServer(("::", port), GraphQLHandler).serve_forever()
