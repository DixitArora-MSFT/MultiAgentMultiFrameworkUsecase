# MultiAgent MultiFramework Demo

A multi-agent content factory that researches Microsoft technology, creates blog and social content, and generates a podcast. It demonstrates three independently deployed agents built with three different frameworks and connected through the A2A protocol.

**Deploy your own:** [From-scratch setup and readiness checks](Option2/SETUP.md). Use your deployment's `devUiUrl` output; there is no shared application URL prerequisite.

**Customer walkthrough:** [guide.md](guide.md)

## Architecture
The solution can run locally or be deployed to Azure with `azd up` from the `Option2` folder after the setup prerequisites are met. Default lab mode uses Azure OpenAI speech, not a GPU, but still requires ACA Sandboxes preview access. Full GPU mode needs additional configuration and quota; see the setup guide. The optional oversized presentation is no longer in the source checkout, so cloning this branch does not require Git LFS downloads; diagrams and licensing remain.

### High Level Architecture
The solution has four key components:

1. **Orchestrator and User Interface** - Accepts the topic, invokes the Researcher, and sends its brief to the Creator and Podcaster in parallel.
2. **Agent 1 - Researcher** (LangGraph / Python) — Searches trusted Microsoft and GitHub sources, ranks results, fetches content through isolated ACA Sandboxes, and produces a grounded research brief.
3. **Agent 2 - Creator** (Microsoft Agent Framework / .NET) — Transforms the research brief into an original blog post and social posts, all grounded in real sources.
4. **Agent 3 - Podcaster** (GitHub Copilot SDK / Python) — Converts the research brief into a host-and-guest script, reviews it, and generates audio with Azure OpenAI TTS.

<p align="center"><img src="Docs/architecture.png" alt="Architecture" style="max-width:700px;"></p>

### Detailed Architecture
As you see in more detailed architecture, the solution runs three polyglot AI agents (LangGraph, MS Agent Framework, GitHub Copilot SDK) on Azure Container Apps, using ACA Sandboxes to safely execute AI-generated code with egress locked to allow-listed sites. The agents connect to Microsoft Foundry for AI model inference (GPT-4o, TTS) and are fully instrumented with Application Insights for end-to-end observability.

<p align="center"><img src="Docs/services.png" alt="Services" style="max-width:900px;"></p>

## Source Code

- [Researcher](Option2/Lab/src/agent-research)
- [Creator](Option2/Lab/src/agent-creator)
- [Podcaster](Option2/Lab/src/agent-podcaster)
- [Dev UI](Option2/Lab/src/dev-ui)
- [Azure infrastructure](Option2/infra/main.bicep)
