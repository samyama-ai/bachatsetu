# BachatSetu (`बचत-सेतु`) in Sarvam Cowork (`Managed Agents` & Remote HTTP MCP)

BachatSetu integrates **Sarvam Cowork** (`https://indus.sarvam.ai/indus` & `https://chat.sarvam.ai`) in three ways ([`bachatsetu/cowork_agent.py`](../bachatsetu/cowork_agent.py)):

1. **Live Deployed Cowork Managed Agent (`bachatsetu-cowork-household-auditor`):**
   - **Deployed Agent ID:** `01MARMSQ2WQA6667NR1NF2X3AQ` (`version=3`, deployed via `sma.agents.apply(spec, publish_bindings=True)` in official `sarvam-managed-agents==0.2.0`).
   - Invocable directly from the BachatSetu web UI (**`🤖 Cowork & Voice Agents` → `▶ Run Live Cowork Agent Audit`**, calling `POST /api/cowork/audit` → `sma.agents.run(...)` on `https://chat.sarvam.ai`) or inside the **Indus Cowork** workspace under **Agents**.
2. **Registered Custom Remote Streamable HTTP MCP Connector (`https://bachatsetu.azurewebsites.net/mcp`):**
   - **Registered Cowork MCP App ID:** `01MATSA0E74357CPV6TC5N4DMS` (`auth_type: none`, Streamable HTTP JSON-RPC `2.0`).
   - Exposes three read-only clinical & civic tools (`annotations: {readOnlyHint: true, openWorldHint: false}`) to any Cowork chat, scheduled workflow, or Managed Agent:
     - `verify_medicine_basket`: Salt-exact PMBJP Jan Aushadhi generic verification (`Samyama Graph` + `Sarvam Prism` System-1 safety gate) with `₹0` counted on `SAFETY_BLOCKED` items.
     - `find_jan_aushadhi_kendras`: Official `22,306`-store PMBJP Kendra lookup by 6-digit Indian PIN code with Google Maps GPS links.
     - `match_household_subsidies`: Hard jurisdiction-locked Central + State `myScheme` (`4,693` schemes, `0` cross-state leaks) & `PM Surya Ghar` rooftop-solar benefits.
3. **Published Cowork Workspace Skill ([`cowork/SKILL.md`](../cowork/SKILL.md)):**
   - **Published Skill ID:** `01MARMSPJEPC7P598JYDPWYXNG` (`bachatsetu-household-savings-auditor`), registered programmatically via `create_skill` + `publish_skill(..., scope="workspace")`.

## Adding BachatSetu to Your Own Sarvam Cowork Workspace

1. Open [Indus Cowork → Connectors](https://indus.sarvam.ai/indus/connectors) and click **Add Custom MCP**.
2. Enter Name `BachatSetu`, Server URL `https://bachatsetu.azurewebsites.net/mcp`, Authentication **No sign-in**, tick trust confirmation, and click **Add and Test**.
3. Open **Skills → New Skill → Upload** and upload [`cowork/SKILL.md`](../cowork/SKILL.md) so your scheduled monthly household audit agents enforce zero-hallucination clinical dosage rules.
