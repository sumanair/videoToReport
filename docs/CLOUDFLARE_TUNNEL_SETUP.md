# Cloudflare Tunnel + Personal Domain (Temporary PoC Setup)

This document covers using Cloudflare Tunnel with a personal domain to expose the local backend + MCP server.
This setup is temporary and will be replaced by Azure Container Apps once permissions are available.

## Prerequisites

- A domain you own (example: `<your-domain>`)
- Domain DNS moved to Cloudflare (nameservers updated at registrar)
- `cloudflared` installed locally
- Backend running on `http://localhost:8005`
- MCP server running on `http://localhost:8006`

## 1) Move DNS to Cloudflare

1. Cloudflare → Add/Connect a domain → choose the Free plan.
2. Cloudflare will provide two nameservers (example: `darwin.ns.cloudflare.com`, `kate.ns.cloudflare.com`).
3. GoDaddy → Domain → DNS → Nameservers → Change → “I’ll use my own nameservers”.
4. Replace current nameservers with the two Cloudflare nameservers.
5. Wait for propagation (minutes to hours). Confirm with:
   ```bash
   dig ns <your-domain> @1.1.1.1
   ```

## 2) Create the tunnel

```bash
cloudflared tunnel login
cloudflared tunnel create VideoReport-local
cloudflared tunnel list
```

This creates a tunnel UUID and a credentials file in `~/.cloudflared/`.

## 3) Local tunnel config

We keep the config in the repo root:

`cloudflared-config.yaml`

```yaml
tunnel: <TUNNEL-UUID>
credentials-file: /Users/<you>/.cloudflared/<TUNNEL-UUID>.json

ingress:
  - hostname: backend.<your-domain>
    service: http://localhost:8005
  - hostname: mcp.<your-domain>
    service: http://localhost:8006
  - service: http_status:404
```

Replace `<TUNNEL-UUID>` and `<you>`.

## 4) Create DNS routes

```bash
cloudflared tunnel route dns VideoReport-local backend.<your-domain>
cloudflared tunnel route dns VideoReport-local mcp.<your-domain>
```

Verify DNS resolves (may take a few minutes to propagate):
```bash
dig backend.<your-domain> @1.1.1.1
dig mcp.<your-domain> @1.1.1.1
```

## 5) Run the tunnel

```bash
cloudflared tunnel --config ./cloudflared-config.yaml run
```

## 6) Test endpoints

- Backend health:
  ```
  https://backend.<your-domain>/health
  ```
- MCP endpoint:
  ```
  https://mcp.<your-domain>/mcp
  ```

### Live check (curl)

```bash
curl https://backend.<your-domain>/health
```

```bash
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' \
  "https://mcp.<your-domain>/mcp"
```

If `curl` fails with "Could not resolve host", DNS is not propagated yet.
Re‑check DNS routes and run the `dig` commands above.

## Notes

- Keep backend and MCP running locally before starting the tunnel.
- For MCP, use JSON‑RPC to call tools (see `mcp_server/README.md`).
- This Cloudflare setup will be replaced by Azure Container Apps once provider permissions are granted.
