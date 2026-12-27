# BachatSetu (`बचत-सेतु`) in Sarvam Voice Agents (`Samvaad`)

BachatSetu integrates **Sarvam Voice Agents (`Samvaad`)** in two complementary layers so both live browser/phone callers and automated CI tests work seamlessly:

1. **Live Deployed Samvaad Helpline Agent (`BachatSetu Jan Aushadhi Helpline`):**
   - **Deployed App ID:** `BachatSetu--27d62cec-b603` (Committed `v3` on `https://indus.sarvam.ai/samvaad`)
   - **Voice & Languages:** `Shubh - Hinglish Ad Voice`, opening in Hindi (`नमस्ते! बचत-सेतु जन औषधि हेल्पलाइन में आपका स्वागत है...`) with live mid-call language switching enabled across **all 11 supported Indian languages** and a **3-minute max call duration** cap.
   - **Mid-Call HTTPS API Tool (`verify_medicine`):** Invokes [`POST https://bachatsetu.azurewebsites.net/api/samvaad/verify-medicine`](../app.py) mid-conversation to verify exact multi-salt + strength PMBJP Jan Aushadhi generic prices (via pure-Rust `Samyama Graph` + `Sarvam Prism`) and resolve the caller's nearest `PMBJK` Kendra store by 6-digit PIN code.
   - **Zero-Key-Exposure Single-Use Call URL Minting (`POST /api/samvaad/call-url`):** The backend exchanges `SARVAM_AGENT_KEY` server-side against `GET https://apps.sarvam.ai/api/app-runtime/orgs/{SAMVAAD_ORG_ID}/workspaces/{SAMVAAD_WORKSPACE_ID}/apps/{SAMVAAD_APP_ID}/url?interaction_type=call` (and `interaction_type=text`) so browser callers connect directly to `wss://apps.sarvam.ai/...` without ever exposing `SARVAM_AGENT_KEY` to the client.

2. **Typed `sarvam-conv-ai-sdk` (`1.1.1`) Lifecycle Tools & Standard Webhooks ([`bachatsetu/samvaad_voice_agent.py`](../bachatsetu/samvaad_voice_agent.py)):**
   - `BachatSetuSamvaadOnStartTool(SarvamOnStartTool)`: injects `25` pharmaceutical `speech_hotwords` and regional `SarvamToolLanguageName`.
   - `BachatSetuVerifyMedicineSamvaadTool(SarvamTool)`: executes `engine.analyze_basket(..., use_prism=True)`, updates `SarvamToolContext` `agent_variables`, transitions `collect_prescription -> present_savings`, and returns a validated `SarvamToolOutput`.
   - `BachatSetuSamvaadOnEndTool(SarvamOnEndTool)`: archives `SarvamInteractionTranscript` metadata for caregiver WhatsApp follow-up.
   - `POST /api/samvaad/webhook`: verifies Standard Webhooks HMAC-SHA256 (`v1,<base64>`) turn events.

## Reproducing / Self-Hosting Your Own Samvaad Agent

1. Open [Sarvam Voice Agents](https://indus.sarvam.ai/samvaad/build/my-agents) and click **Create from scratch**.
2. Set the greeting, allow all 11 Indian languages, set max call length to `3` minutes, and add an HTTP `POST` tool `verify_medicine` pointing to `<your-https-host>/api/samvaad/verify-medicine`.
3. Commit a version, then open [Voice Agents Settings → API Key](https://indus.sarvam.ai/samvaad/settings/api-key) and create an API key.
4. Set `SAMVAAD_ORG_ID`, `SAMVAAD_WORKSPACE_ID`, `SAMVAAD_APP_ID`, and `SARVAM_AGENT_KEY` in `.env` (see [`.env.example`](../.env.example)).
