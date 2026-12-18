# From source to Azure Container Apps

This guide covers a **new deployment**, not a pre-provisioned event lab. Commands below are PowerShell 7 (`pwsh`); run them only when you intend to create billable Azure resources. Offline checks do not prove cloud readiness.

## 1. Clone and prerequisites

From a directory where you keep source:

```powershell
git clone https://github.com/DixitArora-MSFT/MultiAgentMultiFrameworkUsecase.git
Set-Location MultiAgentMultiFrameworkUsecase
```

You need Git, [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli), [Azure Developer CLI](https://learn.microsoft.com/azure/developer/azure-developer-cli/install-azd), and PowerShell 7 on PATH. Cloning this public repository does not require enterprise Git access. Use a current AZD release supporting Container Apps remote builds and PowerShell hooks. No Foundry AZD extension is needed. Internet access is needed for GitHub, Azure management/data endpoints, ACR Tasks, container base images and package feeds. The default services use **remote ACR builds**; local Docker, Python and .NET SDKs are not required to deploy. Offline application tests need Python 3.11+ and test dependencies; native Creator development needs .NET 10. Local Compose needs Docker and its own Azure credentials.

This public repository starts with a fresh snapshot of the updated source. The optional 307 MB presentation and its historical LFS pointers are not included. A normal clone needs neither Git LFS nor its download budget. Code, diagrams in `Docs`, and licenses in `Option2` remain. Do not run `git lfs pull` to deploy this application.

## 2. Subscription readiness (required before provision)

Arrange these with the subscription administrator; the offline hook does **not** register providers, request access, grant roles, or check live quota:

- A paid Azure subscription with permission to create a resource group and the resources below. Resource Contributor alone cannot create role assignments. Use Owner, or Contributor plus User Access Administrator / Role Based Access Control Administrator at the necessary scope, subject to your organization's assignment conditions/policies.
- Registered resource providers: `Microsoft.App`, `Microsoft.ContainerRegistry`, `Microsoft.CognitiveServices`, `Microsoft.ManagedIdentity`, `Microsoft.Storage`, `Microsoft.OperationalInsights`, and `Microsoft.Insights`. Full mode also uses `Microsoft.Network`. The deployer needs ACR Tasks build/push rights and permission to read registry/storage keys; the template uses these for image pulls and audio storage.
- **ACA Sandboxes preview access in the target subscription and deployment region**, including the `Microsoft.App/sandboxGroups@2026-02-01-preview` API and Sandbox Group Data Owner role. **Both lab and full mode provision this resource.** Turning off the UI sandbox checkbox does not remove this provisioning dependency. Confirm the current preview onboarding/registration requirements with the service; provider registration alone is insufficient.
- A supported Foundry project/account region with available **chat AND speech models**, the chosen versions/SKUs, and enough model quota/capacity. Model quota is scoped by subscription, region, model and deployment type; capacity `1` is a SKU-specific unit, not an assurance of usable throughput. The historical defaults below are configurable, **not an availability or non-retirement guarantee**. If the selected model/version is retired or unavailable, choose a currently available compatible model before deploying. Chat must support the application's chat-completions/tool workflow; speech must support its `audio/speech`, `nova`/`onyx` and WAV requests.
- Full mode additionally requires an ACA region offering `Consumption-GPU-NC8as-T4`, subscription GPU quota/capacity, VNet/private endpoint permissions, Premium Azure Files NFS availability, and acceptance/review of XTTS-v2 model/voice licensing. The image sets `COQUI_TOS_AGREED=1`; review that before building it. GPU, NFS and model downloads incur additional cost.

Do not assume `westus3`, `northcentralus`, or any arbitrary region supports all of these previews/models. `AZURE_LOCATION` must satisfy ACA/sandbox requirements (plus GPU/NFS in full mode). `AZURE_AI_LOCATION` can select a different region for Foundry and both models; empty means `AZURE_LOCATION`. Verify this may move inference data across regions and that it meets your policy. See [model regions](https://learn.microsoft.com/azure/ai-foundry/openai/concepts/models), [quota](https://learn.microsoft.com/azure/ai-foundry/openai/how-to/quota), and [Container Apps GPU availability](https://learn.microsoft.com/azure/container-apps/gpu-serverless-overview).

With authorization, these **read-only, online** commands help verify the target; they do not establish sandbox preview access or guarantee capacity:

```powershell
az account show --query '{subscription:id,tenant:tenantId,name:name}' -o json
az provider show --namespace Microsoft.App --query registrationState -o tsv
# Repeat provider show for every namespace above.
az cognitiveservices model list --location <ai-region> -o table
az cognitiveservices usage list --location <ai-region> -o table
```

Have an administrator register missing providers and obtain the required preview/quota approvals. Check IAM at the actual deployment scopes; do not silently change subscription or replace managed identity with keys to bypass a failure.

## 3. Authenticate and configure

From the **repository root**:

```powershell
az login --tenant <tenant-id>
az account set --subscription <subscription-id>
az account show --query '{subscription:id,tenant:tenantId}' -o json
azd auth login --tenant-id <tenant-id>
Set-Location Option2
azd env new <unique-environment-name>
azd env set AZURE_SUBSCRIPTION_ID <subscription-id>
azd env set AZURE_LOCATION <verified-aca-sandbox-region>
azd env set CONTENT_FACTORY_MODE lab
# Optional if Foundry/models require a different region:
azd env set AZURE_AI_LOCATION <verified-ai-region>
```

AZ CLI and AZD have separate sign-ins; verify both use the intended tenant/subscription. Do not copy someone else's `.azure` environment or commit it. An unset mode defaults to `lab`; any other value than `lab` or `full` fails. These settings are passed from AZD to `infra/main.parameters.json`:

| AZD environment setting | Default | Meaning |
|---|---|---|
| `AZURE_BASE_NAME` | `maw` | 2-12 lowercase letters/digits, starting with a letter; choose a different base for another deployment in the same resource group |
| `AZURE_AI_LOCATION` | empty | Foundry/model region override |
| `AZURE_OPENAI_DEPLOYMENT` | `gpt-4o` | Chat deployment alias used by all agents |
| `AZURE_OPENAI_MODEL_NAME` / `AZURE_OPENAI_MODEL_VERSION` | `gpt-4o` / `2024-11-20` | Model and version, independent of the alias |
| `AZURE_OPENAI_MODEL_SKU` / `AZURE_OPENAI_MODEL_CAPACITY` | `GlobalStandard` / `1` | Chat deployment type and positive integer capacity |
| `AZURE_OPENAI_TTS_DEPLOYMENT` | `tts-1` | Speech deployment alias, also injected into Podcaster |
| `AZURE_OPENAI_TTS_MODEL_NAME` / `AZURE_OPENAI_TTS_MODEL_VERSION` | `tts` / `001` | Speech model and version |
| `AZURE_OPENAI_TTS_MODEL_SKU` / `AZURE_OPENAI_TTS_MODEL_CAPACITY` | `Standard` / `1` | Speech deployment type and positive integer capacity |

For example, `azd env set AZURE_OPENAI_MODEL_VERSION <available-version>` selects an approved version; do not copy placeholders literally. Changing the deployment alias alone does not select a different underlying model. The template creates its own account/models and grants its agents access to that account; it is not a bring-your-own-endpoint workflow.

### Lab versus full

- **Lab (default, recommended first deployment):** four CPU apps, Foundry chat and Azure OpenAI speech, storage, registry, telemetry and sandbox preview. It is not offline, free, or preview-free. Keep `tts-server` commented in `azure.yaml`.
- **Full (advanced GPU path):** before provisioning a **new environment**, set `CONTENT_FACTORY_MODE full` **and uncomment the entire `tts-server` service block in `azure.yaml`**. Supply licensed, valid, nonempty **`host-female.wav` and `guest-male.wav`** recordings under `Lab/src/tts-server/voice_samples` before the remote build; this checkout includes no recordings. The pre-provision hook rejects service/mode mismatches and missing/empty samples (it does not validate audio quality). This adds GPU TTS, VNet, NFS/private endpoint/DNS and model storage. Azure OpenAI speech is still provisioned as fallback. Do not switch an existing lab environment to full: ACA VNet settings cannot simply be changed in place. Allow for GPU image builds, model downloads and cold start; the CPU deployment timing does not apply. This is not a one-click or cloud-verified GPU recipe: inspect TTS revision/init-container logs, model files and GPU readiness before claiming XTTS audio works. A successful podcast can be Azure OpenAI fallback, not proof of GPU inference.

## 4. Check, then deploy

From `Option2`, the following check is **offline** and installs nothing:

```powershell
pwsh -NoProfile -File .\scripts\preflight.ps1
# With an already installed standalone Bicep CLI (no Azure call):
bicep build .\infra\main.bicep --stdout > $null
```

A direct script invocation reads the **process environment**, not AZD's saved environment. For a full-mode offline check, set `$env:CONTENT_FACTORY_MODE='full'` in that shell (and any overrides you want checked). During `azd up`/`azd provision`, AZD supplies its saved values to the hook. The hook checks installed commands and basic mode/capacity/naming configuration, not credentials, model compatibility, preview access, deployment duration or cloud policy. Bicep may report missing preview type metadata; compilation is not server-side API validation. Review all warnings rather than assuming yellow output is harmless.

After the readiness gates above, the following is **online and billable**:

```powershell
azd up
```

Select/confirm the configured subscription and location. AZD provisions resources, builds images in ACR and deploys the services. Provisioning initially uses placeholder images: a completed provision is **not** a working application until the builds/deployments succeed. No fixed deployment duration is guaranteed. If a stage fails, fix the actual error, then retry `azd provision` or `azd deploy` as appropriate in the same environment; do not create duplicate deployments to mask it.

## 5. Find and verify your deployment

Use the outputs of **your** deployment (`azd env get-values` in `Option2`), not a shared demo URL. Treat that command's output as sensitive: the existing template emits `storageConnectionString` and it must not be pasted into tickets/logs. Expected URL outputs are `devUiUrl`, `agentResearchUrl`, `agentCreatorUrl`, `agentPodcasterUrl`, and the three `*A2ACard` URLs. Default names are `maw-ui`, `maw-research`, `maw-creator`, `maw-podcast`, `maw-cae`, `maw-law`, `maw-appi`, `maw-sbx`, and `maw-proj`; Foundry is `maw-fdy-<suffix>`. ACR/storage use alphanumeric names with the same derived suffix. The resource group is the one selected/created by AZD, not a fixed event-lab group. Changing `AZURE_BASE_NAME` changes these names. URLs derive from the deployed ingress FQDN; they are not predictable from a sample region/domain.

From PowerShell, replacing placeholders with those output URLs:

```powershell
Invoke-WebRequest <devUiUrl>                         # HTTP 200, actual Dev UI HTML
Invoke-RestMethod <agentResearchUrl>/health          # status: healthy
Invoke-RestMethod <agentCreatorUrl>/health           # status: healthy
Invoke-RestMethod <agentPodcasterUrl>/health         # status: healthy
Invoke-RestMethod <agentResearchA2ACard>              # researcher discovery card
# Repeat discovery checks with agentCreatorA2ACard and agentPodcasterA2ACard.
```

These are real routes but **process/discovery checks only**: they do not test model permission, quota, sandbox execution, blob upload or speech. Confirm the UI shows the three agents and expected endpoints (not localhost), and that revisions use built images rather than `containerapps-helloworld`. Full mode's TTS ingress is internal: check `/health` from within its ACA environment; require HTTP 200, `status=ready`, `gpu_available=true`, and both voices before a GPU demonstration.

**Optional paid smoke demo:** use a nonsensitive topic in the UI and run the pipeline once. Verify research sources and sandbox status (when selected), Creator blog/social results, Podcaster completed task, and playable nonempty audio. Review errors and traces in `<baseName>-appi`. The Creator and Podcaster receive the Researcher's brief in parallel. This run calls models, public sources, sandbox APIs and storage; it is not part of offline validation.

## Troubleshooting and boundaries

| Symptom | Action |
|---|---|
| LFS budget exceeded | Clone this updated branch normally; historical checkouts may still need the skip-smudge command above. Do not download the optional deck for deployment. |
| `MissingSubscriptionRegistration` | Ask the administrator to register the named provider in the correct subscription; rerun readiness checks. |
| Sandbox API/region/feature error | Confirm subscription preview enrollment, supported region/API and sandbox roles with the service. Neither lab mode nor unchecking the UI bypasses provisioning. |
| Model/version/SKU unavailable, insufficient quota, 429 | Check the selected AI region's live catalog and quota for **both** deployments. Set the supported tuple/capacity, obtain quota or wait for capacity; do not treat a health response as an inference check. |
| `AuthorizationFailed` on role assignment | Verify deployer role-assignment rights at the named scope and policy/conditions; Contributor alone is insufficient. Allow managed-identity role propagation after provision. |
| Runtime 401/403 | Inspect the failing service and its managed identity's OpenAI User role; distinguish A2A access from model access. Do not disable Entra auth to hide an error. |
| Remote build/image pull fails | Inspect ACR Tasks/build logs, registry permissions, package/base-image reachability and policy. Local Docker is not used by default. |
| Full-mode timeout or fallback audio | Check GPU quota/profile, revision/startup/init logs, NFS mount/DNS, model download and voice files. Diagnose XTTS separately from successful Azure speech fallback. |

The intended demo topology exposes the UI and agent ingresses publicly. Models use Entra managed identities with local auth disabled. **This is not a private-network or end-user-authenticated production deployment**: the A2A shared token is delivered to the browser, ACR uses admin pull credentials, and podcast uploads use a storage account key with read SAS links. Full mode's private NFS endpoint does not privatize the rest of the system. Prompt/response telemetry is enabled: use nonsensitive data and review retention/access before a demo.

From `Option2`, `azd down` is destructive and can remove this environment's deployed resources and podcast data; inspect the subscription, resource group and deletion plan first. Use a dedicated resource group. Separately created Foundry gateways/registrations/evaluation assets, external registries, quota approvals and resources outside this AZD environment may remain and need their own owner-approved cleanup. Do not delete shared resources or assume stopping the UI stops model, GPU, NFS, logs or storage charges.
