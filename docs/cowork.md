# BachatSetu (`बचत-सेतु`) in Sarvam Cowork (`Managed Agents` & Remote Streamable HTTP MCP)

BachatSetu integrates **Sarvam Cowork** (`https://indus.sarvam.ai/indus` & `https://chat.sarvam.ai`) across four production surfaces ([`bachatsetu/cowork_agent.py`](../bachatsetu/cowork_agent.py)):

1. **Live Deployed Persistent Cowork Managed Agent (`bachatsetu-cowork-household-auditor`):**
   - **Deployed Agent ID:** `01MARMSQ2WQA6667NR1NF2X3AQ` (`version=5`, deployed via `sma.agents.apply(spec, publish_bindings=True)` in official `sarvam-managed-agents==0.2.0` with server-side `mcp_servers=[mcp_server(url="https://bachatsetu.azurewebsites.net/mcp", name="bachatsetu")]` and zero client-only function callbacks).
   - Invocable directly from the **Screen-1 `🤖 Cowork` primary tab** (`🤖 Run Live Sarvam Cowork Monthly Audit →`, calling `POST /api/cowork/audit`) or inside **Indus Cowork → Agents**.
2. **Dual SDK + Direct REST Session Streaming (`https://chat.sarvam.ai`):**
   - Executes turns via `sma.agents.sessions.create` + `sma.agents.sessions.turns.stream` (`x-panja-origin: managed_agents`), backed by direct `POST /v1/conversations` + `POST /v1/responses` SSE streaming (`run_cowork_direct_rest_turn`) and a deterministic `cowork/SKILL.md` offline fallback (`GET /api/cowork/settings`).
3. **Registered Custom Remote Streamable HTTP MCP Connector (`https://bachatsetu.azurewebsites.net/mcp`):**
   - **Registered Cowork MCP App ID:** `01MATSA0E74357CPV6TC5N4DMS` (`auth_type: none`, Streamable HTTP JSON-RPC `2.0`).
   - Exposes **5 read-only clinical & civic tools** (`annotations: {readOnlyHint: true, openWorldHint: false}`):
     - `verify_medicine_basket`: Salt-exact PMBJP Jan Aushadhi generic verification (`Samyama Graph` + `Sarvam Prism` System-1 safety gate) with `₹0` counted on `SAFETY_BLOCKED` items.
     - `find_jan_aushadhi_kendras`: Official `22,306`-store PMBJP Kendra lookup by 6-digit Indian PIN code with Google Maps GPS links.
     - `match_household_subsidies`: Hard jurisdiction-locked Central + State `myScheme` (`4,693` schemes, `0` cross-state leaks) & `PM Surya Ghar` rooftop-solar benefits.
     - `plan_annual_refill_ledger`: Carryover-aware 12-month (`Jan–Dec 2027`) integer strip shopping schedule & quarterly Rupee savings milestones.
     - `compare_family_member_prescriptions`: Multi-member Indian household prescription audit (Father, Mother, Grandparent, Child) with per-member savings & safety guardrails.
4. **Published Cowork Workspace Skill ([`cowork/SKILL.md`](../cowork/SKILL.md)):**
   - **Published Skill ID:** `01MARMSPJEPC7P598JYDPWYXNG` (`bachatsetu-household-savings-auditor`), registered programmatically via `create_skill` + `publish_skill(..., scope="workspace")`.

## Adding BachatSetu to Your Own Sarvam Cowork Workspace

1. Open [Indus Cowork → Connectors](https://indus.sarvam.ai/indus/connectors) and click **Add Custom MCP**.
2. Enter Name `BachatSetu`, Server URL `https://bachatsetu.azurewebsites.net/mcp`, Authentication **No sign-in**, tick trust confirmation, and click **Add and Test**.
3. Open **Skills → New Skill → Upload** and upload [`cowork/SKILL.md`](../cowork/SKILL.md) so your scheduled monthly household audit agents enforce zero-hallucination clinical dosage rules.
