# MultiAgent MultiFramework Demo Guide

## Deploy and find your demo URL

Follow [from-scratch setup](Option2/SETUP.md) first, including subscription, preview/region, model/quota and role prerequisites. From `Option2`, use your `devUiUrl` deployment output (`azd env get-values`); do not reuse another environment's URL. The default UI resource name is `maw-ui`. Lab mode is CPU plus Azure OpenAI speech; both modes provision ACA Sandboxes preview. Full mode also requires enabling the GPU service and obtaining GPU capacity.

## One-Sentence Story

One research brief is created with LangGraph and then sent through A2A calls to two parallel specialists: a Microsoft Agent Framework content creator and a GitHub Copilot SDK podcaster.

## Simple Architecture

```text
                          User enters a topic
                                  |
                                  v
                    Orchestrator and Dev UI
                                  |
                                  | A2A call
                                  v
                 Agent 1: Researcher (LangGraph)
                 Searches, ranks, reads, and creates
                         one research brief
                                  |
                    +-------------+-------------+
                    |                           |
                    | A2A call                  | A2A call
                    v                           v
       Agent 2: Creator                 Agent 3: Podcaster
       Microsoft Agent Framework        GitHub Copilot SDK
       Creates blog + social posts      Creates script + audio
                    |                           |
                    +-------------+-------------+
                                  |
                                  v
                         Results shown in UI
```

Important: the Creator and Podcaster run in parallel. The Podcaster receives the Researcher's brief, not the Creator's output.

## Five-Minute Customer Demo

### 1. Show the running application

Open your `devUiUrl` and point out the three healthy agent cards. Health proves process availability, not model or sandbox access. Running the pipeline below is an optional paid smoke demo; use nonsensitive data.

Say:

> This solution runs three independently deployed agents. Each agent uses a different framework, but they communicate using the same A2A protocol.

### 2. Show Agent 1: LangGraph Researcher

Open:

`Option2\Lab\src\agent-research\agent.py`

Show these sections:

| Code | What it proves | Simple explanation |
|---|---|---|
| `from langgraph.graph import StateGraph, END` | Uses LangGraph | LangGraph is the map connecting the research jobs. |
| `class ResearchState(TypedDict)` | Shared workflow state | This is the backpack passed between every step. |
| `search_docs`, `search_code`, `search_blogs` | Multiple research tools | Three librarians search documentation, code, and news. |
| `rank_sources` | LLM-based ranking | AI sorts the books from most useful to least useful. |
| `fetch_content_sandboxed` | ACA Sandbox isolation | Websites are opened inside safe playrooms with network fences. |
| `synthesize` | Research brief creation | The useful findings are packed into one report. |
| `build_graph` | LangGraph workflow | The nodes are jobs and the edges determine what happens next. |

The LangGraph sequence is:

```text
plan
  -> search Microsoft Learn
  -> search GitHub
  -> search blogs and updates
  -> rank sources
  -> fetch content
  -> synthesize research brief
```

Say:

> The Researcher uses LangGraph as a state machine. Every node performs one job, updates the shared state, and hands it to the next node.

### 3. Show the A2A fan-out

Open:

`Option2\Lab\src\dev-ui\index.html`

Search for:

```javascript
var agent2Promise = fetch(getAgent2Url() + '/a2a'
```

and:

```javascript
var agent3Promise = fetch(getAgent3Url() + '/a2a'
```

Both requests contain:

```javascript
data: { research_brief: brief }
```

Say:

> The orchestrator sends the same grounded research brief to Agents 2 and 3 through separate A2A calls. They run concurrently, which reduces the total response time.

### 4. Show Agent 2: Microsoft Agent Framework Creator

Open:

`Option2\Lab\src\agent-creator\AgentCreator\ContentFactoryWorkflow.cs`

Show:

```csharp
var workflowBuilder = new WorkflowBuilder(briefInput)
    .AddEdge(briefInput, blogGeneration)
    .AddEdge(blogGeneration, socialGeneration)
    .AddEdge(socialGeneration, output)
    .WithOutputFrom(output);
```

This is the Creator's internal workflow:

```text
Research brief -> Blog writer -> Social writer -> Final package
```

Then show where the received brief enters the workflow:

```csharp
await using var run =
    await InProcessExecution.RunStreamingAsync(workflow, researchBrief);
```

To show the A2A receiving endpoint, open:

`Option2\Lab\src\agent-creator\AgentCreator\Program.cs`

Search for:

```csharp
app.MapPost("/a2a"
```

The endpoint extracts the brief and calls:

```csharp
var result = await workflow.RunAsync(brief);
```

Say:

> The A2A endpoint is the Creator's front desk. It receives the Researcher's package and places it onto a Microsoft Agent Framework assembly line that produces a blog and social posts.

To prove the package dependencies, open:

`Option2\Lab\src\agent-creator\AgentCreator\AgentCreator.csproj`

Show the `Microsoft.Agents.AI` and `Microsoft.Agents.AI.Workflows` package references.

### 5. Show Agent 3: GitHub Copilot SDK Podcaster

#### What does the Podcaster use?

The Podcaster receives three things directly from the Researcher:

- **Topic** - what the podcast is about
- **Summary** - the Researcher's main findings
- **Sources** - real titles, URLs, and page content used to ground the conversation

It re-fetches up to five leading sources, asks the GitHub Copilot SDK to create a host-and-guest conversation, reviews and improves the script, and then converts it to audio.

```text
Research topic + summary + sources
                 |
                 v
       GitHub Copilot SDK script
                 |
                 v
        Review and improve script
                 |
                 v
              Audio
```

Say:

> The Researcher gives the Podcaster a topic, a summary, and trusted source material. GitHub Copilot SDK turns those grounded facts into a natural conversation, reviews the script, and then the application converts it into audio.

Open:

`Option2\Lab\src\agent-podcaster\script_generator.py`

Show the SDK import:

```python
from copilot import CopilotClient, define_tool
from copilot.session import PermissionHandler
```

Show the client:

```python
client = CopilotClient()
await client.start()
```

Show the Copilot session:

```python
session = await client.create_session(
    model=_get_model(),
    provider=_get_azure_provider(),
    system_message={"content": system_prompt},
    infinite_sessions={"enabled": False},
    tools=[fetch_url_tool],
    on_permission_request=PermissionHandler.approve_all,
)
```

Show the prompt being sent:

```python
event = await session.send_and_wait(
    user_prompt,
    timeout=120,
)
```

To prove the package dependency, open:

`Option2\Lab\src\agent-podcaster\pyproject.toml`

Show:

```toml
"github-copilot-sdk==0.3.0"
```

Say:

> The Podcaster uses the GitHub Copilot SDK as an agent runtime. It creates a session, supplies instructions and a custom content-fetching tool, generates a two-person script, critiques the script, and refines it before TTS creates the audio.

### 6. Show the Podcaster's A2A receiver

Open:

`Option2\Lab\src\agent-podcaster\main.py`

Show:

```python
@app.post("/a2a")
async def handle_task(...)
```

It extracts the Researcher's brief:

```python
research_brief = data.get("research_brief", data)
```

It starts the asynchronous podcast job:

```python
bg_task = asyncio.create_task(
    generate_podcast(task_id, research_brief)
)
```

Then open:

`Option2\Lab\src\agent-podcaster\agent.py`

Show:

```python
topic = research_brief.get("topic", "Unknown Topic")
summary = research_brief.get("summary", "")
sources = research_brief.get("sources", [])
```

Say:

> The Podcaster accepts the brief asynchronously because script generation and audio synthesis take longer. The UI receives a task ID and polls until the podcast is ready.

## Framework Proof Summary

| Agent | Framework | Primary proof |
|---|---|---|
| Researcher | LangGraph / Python | `agent-research\agent.py`: `StateGraph` |
| Creator | Microsoft Agent Framework / .NET | `ContentFactoryWorkflow.cs`: `WorkflowBuilder` |
| Podcaster | GitHub Copilot SDK / Python | `script_generator.py`: `CopilotClient` |

## Azure Deployment Proof

Open:

`Option2\azure.yaml`

This maps each source folder to its own Azure Container App service:

- `agent-research`
- `agent-creator`
- `agent-podcaster`
- `dev-ui`

Open:

`Option2\infra\main.bicep`

This defines the Azure resources, including:

- Azure Container Apps
- Azure Container Registry
- Microsoft Foundry and model deployments
- ACA Sandbox Group
- Application Insights and Log Analytics
- Storage for podcast audio
- Managed identities and role assignments

## Closing Message

> This is not one application pretending to have three agents. It is three independently deployed services, built with three different agent frameworks, connected through A2A messages, grounded by one shared research brief, and observed through Azure telemetry.
