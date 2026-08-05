# A Mock Is a Promise — GraphQL demo

## One-time setup

```bash
cd ~/project/apidays-graphql-demo
docker pull specmatic/enterprise:latest
python3 -m venv .venv
.venv/bin/python -m ensurepip --upgrade
.venv/bin/python -m pip install -r requirements.txt
```

## Commands

### GraphQL Mock

```bash
docker run --rm -it --network host -v "$PWD:/usr/src/app" \
  specmatic/enterprise:latest \
  mock contracts/catalog.graphqls --port 8080
```

### Frontend
```bash
python3 -m http.server 3000 --directory frontend
```

### Frontend Test

```bash
node --test frontend/app.test.mjs
```

### Pricing API Mock

```bash
docker run --rm -it --network host -v "$PWD:/usr/src/app" \
  specmatic/enterprise:latest \
  mock contracts/pricing.yaml --examples contracts/pricing_examples --port 9001
```

### Catalogue Service

```bash
.venv/bin/python service/app.py
```

### Contract test against Catalogue Service

```bash
docker run --rm --network host \
  -v "$PWD:/usr/src/app" \
  specmatic/enterprise:latest \
  test
```
