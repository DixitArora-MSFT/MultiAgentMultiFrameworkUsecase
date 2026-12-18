# Infra

Bicep templates and supporting scripts for deploying the lab to Azure.

## main.bicep

Primary deployment template. Default `lab` mode provisions the Container Apps environment, Foundry/AI Services account with configurable chat + speech deployments, Application Insights, Log Analytics, ACR, podcast Storage, ACA Sandboxes preview and four container apps (`agent-research`, `agent-creator`, `agent-podcaster`, `dev-ui`). Full mode adds a fifth (`tts-server`) plus GPU, VNet, Premium NFS storage and private DNS/endpoint resources.

Read [from-scratch setup](../SETUP.md) before deploying: both modes need sandbox preview access and model quota/availability, and full mode requires uncommenting the GPU service in `azure.yaml`. The default base is `maw` (`maw-ui`, `maw-appi`, `maw-proj`, etc.); use actual output URLs, not event-lab names. The model region can differ from the ACA/sandbox region via `AZURE_AI_LOCATION`. `main.parameters.json` wires configurable model tuples and defaults an unset mode to `lab`; Bicep rejects other mode values.

Deploy with [Azure Developer CLI](https://learn.microsoft.com/azure/developer/azure-developer-cli/) from the `Option2/` folder:

```bash
cd Option2
azd up
```

`azd` handles parameter prompting (subscription, region), container builds (`remoteBuild: true`), and post-provision deployment of the apps. The `preprovision` hook runs `scripts/preflight.ps1` for offline checks only; it does not certify cloud readiness. Bicep can be compiled without deploying using an already installed standalone CLI: `bicep build infra/main.bicep --stdout` from `Option2`. Preview schema warnings mean resource properties could not be fully checked offline.

There is no `push-images.ps1` or pre-rendered vendor template in this checkout; use the source-based AZD workflow above. Existing output `storageConnectionString` contains a secret; do not share raw deployment outputs.
