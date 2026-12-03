// Frozen preview fixture; not a production converter.
window.VISION_DATA = {
  "snapshot": "9b3ede3ce209f81d72c5db16b798add6424eefde",
  "nodes": [
    {
      "id": "e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08",
      "title": "Llama Dispatcher",
      "revision": "0.1.4-draft",
      "alias": "LD",
      "path": ".",
      "sourcePath": "CONTEXT.src.md",
      "raw": "# Llama Dispatcher — Local Context Source\n<!-- ctx:node id=\"e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08\" name=\"Llama Dispatcher\" version=\"0.1.4-draft\" adapters=\"agents,goose\" -->\n\n<!-- contextcanon:format Node\nFormat: Node metadata follows the # title: ctx:node id=\"...\" name=\"...\" version=\"...\". Preserve existing identity.\nDetails: CONTEXT-format.md\n-->\n\n<!-- contextcanon:source-help:intro:start -->\nEdit this local Context source; ContextCanon generates CONTEXT.md from it.\nSome sections use a strict syntax. The comments below show the expected format.\nNew Rules, Topics and Resources receive IDs automatically during build; preserve existing IDs.\nSee [the source format guide](CONTEXT-format.md) for examples and editing instructions.\n<!-- contextcanon:source-help:intro:end -->\n\n## Context Imports\n\n<!-- contextcanon:format Context Imports\nFormat: - [Name](location) — `version` — `relationship=parent|reference`; optional indented Why:, then ctx:source metadata. Preserve exact pins; use source list/adopt/update for package identity.\nDetails: CONTEXT-format.md\n-->\n\n<!-- contextcanon-placement-sources:start -->\n<!-- contextcanon-placement-sources:end -->\n\n- [GitHub](contextcanon.yaml) — `0.1.9-draft` — `relationship=parent`\n  <!-- ctx:source id=\"ccf4d7ee-4db1-4110-9ddc-5d70c69cf2bc\" version=\"0.1.9-draft\" normalized-digest=\"a9340895196dda1ef699240a31034fb65496a131561bd8a97ee60e9d8a2fc3a2\" package-digest=\"d47864233115d029523dadf6d27ee5d9367e23eb4ad4ccde53d5eab02d3d6d6d\" -->\n\n## Local Overview\n\n<!-- contextcanon:format Local Overview\nFormat: Ordinary Markdown orientation, local to this Node. Any existing placement identity follows its paragraph/item; do not change it.\nDetails: CONTEXT-format.md\n-->\n\n<!-- contextcanon-placement-overview:start -->\n- Llama Dispatcher is an asynchronous orchestrator and OpenAI-compatible proxy for llama.cpp.\n  <!-- cc:placement-overview id=\"ONB-40902CFCE27F\" -->\n<!-- contextcanon-placement-overview:end -->\n\n## Local Rules\n\n<!-- contextcanon:format Local Rules\nFormat: ### Group, then - **Title:** Statement, then indented Why: Rationale. build adds a missing ctx:rule ID after the entry; preserve existing IDs.\nDetails: CONTEXT-format.md\n-->\n\n<!-- contextcanon-placement-rules:start -->\n### Onboarding placement\n\n- **Keep configuration in its owning layer:** Maintain each configuration fact once in the layer that owns it; do not put engine flags in profiles, model paths in engine files, or duplicate model sampling defaults. Shared instance configuration must not duplicate operating-system-specific runtime paths; launchers should supply machine-local binary and model roots explicitly, with environment variables only as documented optional fallbacks. Backend-specific process environment such as GPU-selection variables belongs in the engine configuration and is applied by Dispatcher when it launches llama.cpp rather than being required in the caller's shell. Instance repositories under `instances/<name>/` are user-owned independent Git repositories: Dispatcher core ignores their contents and must not register or manage them as Git submodules.\n  Why: Clear ownership prevents conflicting configuration, repeated maintenance, and hidden ambient startup state.\n  <!-- ctx:rule id=\"ONB-B97F676A25A3\" -->\n\n- **Configuration precedence:** Configuration is deep-merged in this order: model defaults, instance engine defaults, profile, ensemble model entry; ad-hoc llama.cpp CLI overrides have highest priority.\n  Why: A deterministic precedence order makes the effective llama.cpp configuration predictable.\n  <!-- ctx:rule id=\"ONB-D855038AE157\" -->\n\n- **Use uv for project dependency and execution workflows:** Manage dependencies with uv rather than direct pip, conda, or poetry commands, and run tests or project executions through uv run.\n  Why: The project uses one dependency and execution workflow to keep environments consistent.\n  <!-- ctx:rule id=\"ONB-BEC5C7AA7DF9\" -->\n\n- **Separate observed, declared, and unknown facts:** Strictly separate observed, declared, and unknown facts.\n  Why: Implementation and documentation should not turn assumptions into asserted project facts.\n  <!-- ctx:rule id=\"ONB-B08B43994998\" -->\n\n- **Configuration states intent:** Configuration describes intent; code implements it, never the other way around.\n  Why: Runtime transformation should follow explicit configuration instead of hidden code-side policy.\n  <!-- ctx:rule id=\"ONB-1C62845C8746\" -->\n\n- **Prefer small understandable changes:** Prefer small, understandable changes.\n  Why: Small coherent changes are easier to review, test, and reason about.\n  <!-- ctx:rule id=\"ONB-55B57FDB7635\" -->\n<!-- contextcanon-placement-rules:end -->\n",
      "digests": {
        "normalized": "2ef4e556620cb8474e4e7dc1c06ca3011e3309d6b0572ff4fcb463eb5cb8ed9e",
        "package": "14dd16288a0b0a2ef7b9da3e3a842aa461eb94e9f5f4b34fcad87e4a4b16806e"
      },
      "imports": [
        {
          "id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
          "name": "Development Workflow",
          "normalized_digest": "1076c1f49996c5e253610a3ae2f1a860b495a02ade6100b4237e41ef2933cda5",
          "package_digest": "1a564962bf4bb831e397809503b4208189ce775bb5f2e1f99be6cdc7f27ef1d5",
          "version": "0.3.8-draft",
          "why": null
        },
        {
          "id": "ccf4d7ee-4db1-4110-9ddc-5d70c69cf2bc",
          "name": "GitHub",
          "normalized_digest": "a9340895196dda1ef699240a31034fb65496a131561bd8a97ee60e9d8a2fc3a2",
          "package_digest": "d47864233115d029523dadf6d27ee5d9367e23eb4ad4ccde53d5eab02d3d6d6d",
          "version": "0.1.9-draft",
          "why": null
        }
      ],
      "sources": [
        {
          "id": "ccf4d7ee-4db1-4110-9ddc-5d70c69cf2bc",
          "name": "GitHub",
          "normalized_digest": "a9340895196dda1ef699240a31034fb65496a131561bd8a97ee60e9d8a2fc3a2",
          "package_digest": "d47864233115d029523dadf6d27ee5d9367e23eb4ad4ccde53d5eab02d3d6d6d",
          "relationship": "parent",
          "version": "0.1.9-draft",
          "why": null
        }
      ],
      "removed": [],
      "changes": [],
      "external": false
    },
    {
      "id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "title": "Dispatcher Code",
      "revision": "0.1.3-draft",
      "alias": "DC",
      "path": "src/",
      "sourcePath": "src/CONTEXT.src.md",
      "raw": "# Dispatcher Code — Local Context Source\n<!-- ctx:node id=\"5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a\" name=\"Dispatcher Code\" version=\"0.1.3-draft\" -->\n\n<!-- contextcanon:format Node\nFormat: Node metadata follows the # title: ctx:node id=\"...\" name=\"...\" version=\"...\". Preserve existing identity.\nDetails: CONTEXT-format.md\n-->\n\n<!-- contextcanon:source-help:intro:start -->\nEdit this local Context source; ContextCanon generates CONTEXT.md from it.\nSome sections use a strict syntax. The comments below show the expected format.\nNew Rules, Topics and Resources receive IDs automatically during build; preserve existing IDs.\nSee [the source format guide](CONTEXT-format.md) for examples and editing instructions.\n<!-- contextcanon:source-help:intro:end -->\n\n## Context Imports\n\n<!-- contextcanon:format Context Imports\nFormat: - [Name](location) — `version` — `relationship=parent|reference`; optional indented Why:, then ctx:source metadata. Preserve exact pins; use source list/adopt/update for package identity.\nDetails: CONTEXT-format.md\n-->\n\n<!-- contextcanon-placement-parent:start -->\n- [Llama Dispatcher](..) — `0.1.4-draft` — `relationship=parent`\n  <!-- ctx:source id=\"e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08\" version=\"0.1.4-draft\" normalized-digest=\"2ef4e556620cb8474e4e7dc1c06ca3011e3309d6b0572ff4fcb463eb5cb8ed9e\" package-digest=\"14dd16288a0b0a2ef7b9da3e3a842aa461eb94e9f5f4b34fcad87e4a4b16806e\" -->\n<!-- contextcanon-placement-parent:end -->\n\n## Local Overview\n\n<!-- contextcanon:format Local Overview\nFormat: Ordinary Markdown orientation, local to this Node. Any existing placement identity follows its paragraph/item; do not change it.\nDetails: CONTEXT-format.md\n-->\n\n<!-- contextcanon-placement-overview:start -->\n- Dispatcher code compiles profiles and ensembles into llama.cpp parameters, starts llama.cpp, and collects metrics.\n  <!-- cc:placement-overview id=\"ONB-9434DC39E0AE\" -->\n\n- The Dispatcher proxy exposes configured model aliases to clients, enforces centrally configured request parameters, and forwards effective requests to llama.cpp.\n  <!-- cc:placement-overview id=\"ONB-52671788E89A\" -->\n\n- A proxy-only alias can target a real llama.cpp alias, rewrite the request model, and apply its own policy while sharing the same loaded model in VRAM.\n  <!-- cc:placement-overview id=\"ONB-3AA7204F1FD7\" -->\n\n- chat_template_kwargs is injected by the proxy into requests and is not written to the llama.cpp INI.\n  <!-- cc:placement-overview id=\"ONB-19C8A7718A41\" -->\n\n- Proxy handling distinguishes the client model alias, the resolved backing profile, and the effective target model sent to llama.cpp.\n  <!-- cc:placement-overview id=\"ONB-73A34A2AD35A\" -->\n\n- Ensemble mode starts llama.cpp with the Dispatcher proxy; single-profile mode starts llama.cpp directly from one profile without router INI or proxy aliasing.\n  <!-- cc:placement-overview id=\"ONB-1F0733D8FD42\" -->\n\n- An execution_run represents the main process.\n  <!-- cc:placement-overview id=\"ONB-5E681FFCD08F\" -->\n\n- A serve_model_instance represents one effectively loaded model.\n  <!-- cc:placement-overview id=\"ONB-C4C94C6CDECA\" -->\n\n- metrics_serve refers to both the historical execution run and the specific loaded-model origin.\n  <!-- cc:placement-overview id=\"ONB-3EA477E1491E\" -->\n\n- The Dispatcher proxy is the observation point for original client request parameters; llama.cpp sees the already transformed request.\n  <!-- cc:placement-overview id=\"ONB-1DCD56E83A83\" -->\n<!-- contextcanon-placement-overview:end -->\n\n## Local State\n\n<!-- contextcanon:format Local State\nFormat: Ordinary Markdown describing the current local situation. Any existing placement identity follows its paragraph/item; preserve it.\nDetails: CONTEXT-format.md\n-->\n\n<!-- contextcanon-placement-state:start -->\n- The current runtime keeps compiled alias policy but not a full provenance tree for each value; it can identify dispatcher_policy plus alias/profile context, not the exact originating configuration layer.\n  <!-- cc:placement-state id=\"ONB-CCF62CBAA356\" -->\n\n- The Dispatcher proxy defaults to port 8001.\n  <!-- cc:placement-state id=\"ONB-C4C1FD4D00BE\" -->\n\n- The internal llama.cpp server defaults to port 8081.\n  <!-- cc:placement-state id=\"ONB-C2F8E48BE5EA\" -->\n\n- The Dispatcher proxy currently provides no browser web UI.\n  <!-- cc:placement-state id=\"ONB-9F3DE4C4C5D0\" -->\n\n- Open question: Are existing metrics databases upgraded additively, or is there no migration from older versions and the schema is built fresh?\n  <!-- cc:placement-unresolved id=\"ONB-5D4DB3C8503C\" -->\n\n- Open question: What is the canonical proxy request telemetry table name: metrics_proxy_requests or proxy_requests?\n  <!-- cc:placement-unresolved id=\"ONB-0C719E0D5E75\" -->\n<!-- contextcanon-placement-state:end -->\n\n## Local Rules\n\n<!-- contextcanon:format Local Rules\nFormat: ### Group, then - **Title:** Statement, then indented Why: Rationale. build adds a missing ctx:rule ID after the entry; preserve existing IDs.\nDetails: CONTEXT-format.md\n-->\n\n<!-- contextcanon-placement-rules:start -->\n### Onboarding placement\n\n- **Canonicalize parameter names:** Normalize parameter keys by removing leading dashes, replacing underscores with dashes, and mapping known shorthands or aliases to canonical long forms without leading dashes.\n  Why: One canonical representation prevents silent mismatches across defaults, profiles, ensembles, CLI input, and telemetry.\n  <!-- ctx:rule id=\"ONB-CF84E4C6F53C\" -->\n\n- **Register new llama.cpp parameters:** Add new llama.cpp parameters to PARAM_MAPPING in dispatcher.py when shorthand or spelling canonicalization is required.\n  Why: The mapping is the explicit source for translating accepted aliases into canonical parameter names.\n  <!-- ctx:rule id=\"ONB-984989C18F45\" -->\n\n- **Dispatcher policy overrides managed client values:** For parameters configured by the selected alias, Dispatcher policy overwrites client values; request parameters not managed by that alias pass through unchanged.\n  Why: Central configuration must be authoritative without blocking unrelated OpenAI-compatible or future llama.cpp request fields.\n  <!-- ctx:rule id=\"ONB-A289C8E1C079\" -->\n\n- **Replace chat_template_kwargs as one policy value:** When chat_template_kwargs is configured for an alias, replace the client object with the configured object rather than recursively merging it.\n  Why: The runtime treats chat_template_kwargs as one Dispatcher policy value.\n  <!-- ctx:rule id=\"ONB-011D1E449CE4\" -->\n\n- **Preserve and log request transformation:** Preserve client intent before transformation and log the request resolution and effective values after policy enforcement and optional target remapping.\n  Why: Telemetry must show both what the client requested and what llama.cpp actually received.\n  <!-- ctx:rule id=\"ONB-42B7C96FD895\" -->\n\n- **Do not duplicate prompt content in proxy telemetry:** Exclude messages, prompt, and input from proxy parameter snapshots while retaining request control parameters.\n  Why: Telemetry should capture request controls without duplicating conversation or prompt content.\n  <!-- ctx:rule id=\"ONB-31FE7C306176\" -->\n\n- **Clients must use the Dispatcher proxy:** In ensemble operation, clients must connect to the Dispatcher proxy rather than directly to the internal llama.cpp server.\n  Why: Direct llama.cpp access bypasses virtual aliases, Dispatcher parameter injection, alias remapping, and proxy telemetry.\n  <!-- ctx:rule id=\"ONB-0683CD8DD4E6\" -->\n\n- **Execution runs are immutable historical headers:** Do not modify an execution_runs record after it has been written.\n  Why: execution_runs is the historical run header.\n  <!-- ctx:rule id=\"ONB-E8D9548EEF1A\" -->\n\n- **Record a runtime model instance in every mode:** Record exactly one serve_model_instance even in Single Profile Mode.\n  Why: Evaluations remain homogeneous between single-profile and ensemble modes.\n  <!-- ctx:rule id=\"ONB-A55465DE0A77\" -->\n\n- **Validate FastAPI payloads:** Validate external FastAPI endpoint payloads with Pydantic models or explicit validation.\n  Why: External request data must be checked before it enters orchestration logic.\n  <!-- ctx:rule id=\"ONB-4C56740CAE0C\" -->\n\n- **Keep orchestration non-blocking:** Do not use blocking calls such as time.sleep or subprocess.run in the orchestrator; start subprocesses and consume their logs asynchronously.\n  Why: Blocking calls would stall the asynchronous service.\n  <!-- ctx:rule id=\"ONB-D8F736F7E29E\" -->\n\n- **Benchmark speed error is mandatory:** metrics_bench.speed_error is mandatory.\n  Why: Benchmark measurements should carry their uncertainty.\n  <!-- ctx:rule id=\"ONB-7C2D6BDA8E2A\" -->\n\n- **Perplexity error is mandatory when available:** metrics_eval.perplexity_error is mandatory where available.\n  Why: Evaluation measurements should carry their uncertainty when it can be computed.\n  <!-- ctx:rule id=\"ONB-1E18D00C3698\" -->\n\n- **Repeated measurements require an error value:** Do not record a measurement without an error value when repetitions are available.\n  Why: Repeated measurements provide the information needed to report uncertainty.\n  <!-- ctx:rule id=\"ONB-21DD5242E6FD\" -->\n\n- **Make new behavior previewable before full operation:** Make new features testable first with --compile-only or /debug/preview where applicable.\n  Why: Configuration and request transformations should be inspectable before a full runtime path is exercised.\n  <!-- ctx:rule id=\"ONB-F1D506B24D9F\" -->\n\n- **Future schema evolution safeguards:** For schema evolution, avoid destructive updates to existing measurement data, use PRAGMA user_version, and map migrations in a controlled manner in database_manager.py.\n  Why: Measurement history must remain trustworthy across future schema changes.\n  <!-- ctx:rule id=\"ONB-67CE0D860DA2\" -->\n\n- **Store canonical DB keys and OpenAI JSON keys:** Store parameter names in canonical dashed form in the database, but write OpenAI-compatible request JSON keys with underscores when forwarding to llama.cpp.\n  Why: Internal canonicalization and the external OpenAI-compatible API use different naming conventions.\n  <!-- ctx:rule id=\"ONB-1BE2684D2D39\" -->\n<!-- contextcanon-placement-rules:end -->\n\n## Local Topics\n\n<!-- contextcanon:format Local Topics\nFormat: ### Title, condition text, Required: and/or Optional:, then - Resource: `path` or - Context Node: `node-path`. Resource may have indented Why:. build adds missing Topic/Resource IDs after their entries; preserve existing IDs.\nDetails: CONTEXT-format.md\n-->\n\n<!-- contextcanon-placement-topics:start -->\n### Dispatcher operating reference\n\nWhen operating or troubleshooting Dispatcher serve/bench/eval commands, debug endpoints, CLI overrides, database views, or detailed parameter naming, consult the README operating reference.\n\nRequired:\n- Resource: `../README.md`\n  <!-- ctx:resource id=\"RESOURCE-170CDF801AB6\" -->\n\n<!-- ctx:topic id=\"ONB-5CDAC841D567\" -->\n<!-- contextcanon-placement-topics:end -->\n",
      "digests": {
        "normalized": "3a5ab104bc108d42c5f30cdef7a37882ac92d5149b74b3382871b8e2bf9ab7e3",
        "package": "e0892f928f2af4df26cb0dafc23d1a5d3add16422542dd8654e723f49adf3eef"
      },
      "imports": [
        {
          "id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
          "name": "Development Workflow",
          "normalized_digest": "1076c1f49996c5e253610a3ae2f1a860b495a02ade6100b4237e41ef2933cda5",
          "package_digest": "1a564962bf4bb831e397809503b4208189ce775bb5f2e1f99be6cdc7f27ef1d5",
          "version": "0.3.8-draft",
          "why": null
        },
        {
          "id": "ccf4d7ee-4db1-4110-9ddc-5d70c69cf2bc",
          "name": "GitHub",
          "normalized_digest": "a9340895196dda1ef699240a31034fb65496a131561bd8a97ee60e9d8a2fc3a2",
          "package_digest": "d47864233115d029523dadf6d27ee5d9367e23eb4ad4ccde53d5eab02d3d6d6d",
          "version": "0.1.9-draft",
          "why": null
        },
        {
          "id": "e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08",
          "name": "Llama Dispatcher",
          "normalized_digest": "2ef4e556620cb8474e4e7dc1c06ca3011e3309d6b0572ff4fcb463eb5cb8ed9e",
          "package_digest": "14dd16288a0b0a2ef7b9da3e3a842aa461eb94e9f5f4b34fcad87e4a4b16806e",
          "version": "0.1.4-draft",
          "why": null
        }
      ],
      "sources": [
        {
          "id": "e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08",
          "name": "Llama Dispatcher",
          "normalized_digest": "2ef4e556620cb8474e4e7dc1c06ca3011e3309d6b0572ff4fcb463eb5cb8ed9e",
          "package_digest": "14dd16288a0b0a2ef7b9da3e3a842aa461eb94e9f5f4b34fcad87e4a4b16806e",
          "relationship": "parent",
          "version": "0.1.4-draft",
          "why": null
        }
      ],
      "removed": [],
      "changes": [],
      "external": false
    },
    {
      "id": "6be160b5-112b-459c-8355-17897d446c92",
      "title": "Defaults",
      "revision": "0.1.3-draft",
      "alias": "DF",
      "path": "defaults/",
      "sourcePath": "defaults/CONTEXT.src.md",
      "raw": "# Defaults — Local Context Source\n<!-- ctx:node id=\"6be160b5-112b-459c-8355-17897d446c92\" name=\"Defaults\" version=\"0.1.3-draft\" -->\n\n<!-- contextcanon:format Node\nFormat: Node metadata follows the # title: ctx:node id=\"...\" name=\"...\" version=\"...\". Preserve existing identity.\nDetails: CONTEXT-format.md\n-->\n\n<!-- contextcanon:source-help:intro:start -->\nEdit this local Context source; ContextCanon generates CONTEXT.md from it.\nSome sections use a strict syntax. The comments below show the expected format.\nNew Rules, Topics and Resources receive IDs automatically during build; preserve existing IDs.\nSee [the source format guide](CONTEXT-format.md) for examples and editing instructions.\n<!-- contextcanon:source-help:intro:end -->\n\n## Context Imports\n\n<!-- contextcanon:format Context Imports\nFormat: - [Name](location) — `version` — `relationship=parent|reference`; optional indented Why:, then ctx:source metadata. Preserve exact pins; use source list/adopt/update for package identity.\nDetails: CONTEXT-format.md\n-->\n\n<!-- contextcanon-placement-parent:start -->\n- [Llama Dispatcher](..) — `0.1.4-draft` — `relationship=parent`\n  <!-- ctx:source id=\"e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08\" version=\"0.1.4-draft\" normalized-digest=\"2ef4e556620cb8474e4e7dc1c06ca3011e3309d6b0572ff4fcb463eb5cb8ed9e\" package-digest=\"14dd16288a0b0a2ef7b9da3e3a842aa461eb94e9f5f4b34fcad87e4a4b16806e\" -->\n<!-- contextcanon-placement-parent:end -->\n\n## Local Overview\n\n<!-- contextcanon:format Local Overview\nFormat: Ordinary Markdown orientation, local to this Node. Any existing placement identity follows its paragraph/item; do not change it.\nDetails: CONTEXT-format.md\n-->\n\n<!-- contextcanon-placement-overview:start -->\n- Model defaults under defaults/<model>.yaml own hardware-agnostic sampling defaults.\n  <!-- cc:placement-overview id=\"ONB-C8CEAC1C48B7\" -->\n\n- defaults/engine-templates/ contains copy/fallback templates; the Dispatcher does not use those templates directly when an instance-specific engine exists.\n  <!-- cc:placement-overview id=\"ONB-2BE347492067\" -->\n<!-- contextcanon-placement-overview:end -->\n",
      "digests": {
        "normalized": "74b9bc6839ff59d2df245ece56eacad3b05eff5e0f5eaf5d027bfa2c286ae017",
        "package": "dc0f20a94b5791c5886354ef8e0ed68664ae671deb0ef57ee45c1e8aa4839af2"
      },
      "imports": [
        {
          "id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
          "name": "Development Workflow",
          "normalized_digest": "1076c1f49996c5e253610a3ae2f1a860b495a02ade6100b4237e41ef2933cda5",
          "package_digest": "1a564962bf4bb831e397809503b4208189ce775bb5f2e1f99be6cdc7f27ef1d5",
          "version": "0.3.8-draft",
          "why": null
        },
        {
          "id": "ccf4d7ee-4db1-4110-9ddc-5d70c69cf2bc",
          "name": "GitHub",
          "normalized_digest": "a9340895196dda1ef699240a31034fb65496a131561bd8a97ee60e9d8a2fc3a2",
          "package_digest": "d47864233115d029523dadf6d27ee5d9367e23eb4ad4ccde53d5eab02d3d6d6d",
          "version": "0.1.9-draft",
          "why": null
        },
        {
          "id": "e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08",
          "name": "Llama Dispatcher",
          "normalized_digest": "2ef4e556620cb8474e4e7dc1c06ca3011e3309d6b0572ff4fcb463eb5cb8ed9e",
          "package_digest": "14dd16288a0b0a2ef7b9da3e3a842aa461eb94e9f5f4b34fcad87e4a4b16806e",
          "version": "0.1.4-draft",
          "why": null
        }
      ],
      "sources": [
        {
          "id": "e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08",
          "name": "Llama Dispatcher",
          "normalized_digest": "2ef4e556620cb8474e4e7dc1c06ca3011e3309d6b0572ff4fcb463eb5cb8ed9e",
          "package_digest": "14dd16288a0b0a2ef7b9da3e3a842aa461eb94e9f5f4b34fcad87e4a4b16806e",
          "relationship": "parent",
          "version": "0.1.4-draft",
          "why": null
        }
      ],
      "removed": [],
      "changes": [],
      "external": false
    },
    {
      "id": "ccf4d7ee-4db1-4110-9ddc-5d70c69cf2bc",
      "title": "GitHub",
      "revision": "0.1.9-draft",
      "alias": "GH",
      "path": ".context/versions/dbdfd1055f0f7f14/",
      "sourcePath": ".context/versions/dbdfd1055f0f7f14/CONTEXT.md",
      "raw": "# GitHub — Official Context\n\n> [!CAUTION]\n> **GENERATED FILE — DO NOT EDIT.**\n> This is the compact official entry for this Context Node.\n> Together with `CONTEXT/` it forms the human/agent-facing Official Context Package.\n>\n> Edit [CONTEXT.src.md](CONTEXT.src.md) instead.\n\n**Node:** GitHub  \n**Context version:** `0.1.9-draft`\n\n**Resulting imported Contexts:**\n\n- **Development Workflow** — `0.3.8-draft` — direct Parent Context — [inspect accepted carrier](../development-workflow/CONTEXT.md)\n\n## Local Overview\n\nConcrete provider for projects that use ordinary GitHub infrastructure to implement the Development Workflow. The inherited workflow keeps the familiar Issue, branch, Pull Request, review, checks and merge lifecycle; this Node makes those terms mean the corresponding objects in the project's GitHub repository.\n\n## How to use this context\n\nApply all Rules below to every task in this Node.\n\nFor the current task, evaluate each Topic condition. When one matches, read every **Required** target before continuing; read **Optional** targets only when useful.\n\n## Rules from Development Workflow\n\n### Recoverable planning\n\n#### `CCW-010` — Back every change with an Issue\n\nBefore implementation, framework-context, or substantial documentation changes, ensure an Issue records why the change exists; it may be brief.\n\n#### `CCW-001` — Plan a coherent change block before editing\n\nBefore starting a new coherent development block, record a short purpose and checklist in the project's durable planning surface; use `PLAN.md` when the project follows this workflow convention.\n\n#### `CCW-002` — Checkpoint completed plan items immediately\n\nWhen a listed step is actually complete, mark its `PLAN.md` checkbox `[x]` immediately rather than reconstructing completion at the end of a long session.\n\n#### `CCW-003` — Keep recovery-critical knowledge in the repository\n\nPut decisions, active constraints, accepted state, and next steps needed to resume work in repository documentation such as `PLAN.md`, `STATE.md`, or the project's equivalent rather than relying on chat history or model memory.\n\n#### `CCW-007` — Resume recent explicit continuation without re-proving unchanged state\n\nWhen the project owner resumes work after a short conversational interruption, explicitly says to continue, and reports no intervening repository changes, continue from the last established branch/PR state unless a repository operation gives evidence that it changed. Do not spend a new work cycle re-checking already established repository facts merely to prove that nothing happened.\n\n### Transparent machine semantics\n\n#### `CCW-012` — Mark machine-significant Markdown explicitly\n\nWhen Markdown is also parsed, compiled, extracted, or otherwise given machine-significant meaning, every field or wording whose value affects machine semantics must live in an explicitly marked machine structure rather than being inferred from ordinary presentation prose. Keep that machine significance recognizable in rendered and review surfaces; rendering may style or summarize the control structure, but must not make the machine/human boundary indistinguishable.\n\n#### `CCW-015` — Render repository-local Markdown links URL-safely\n\nWhen writing Markdown links to repository-local files or directories, keep the real filesystem path as the semantic source of truth but percent-encode the Markdown link destination as a URI path instead of embedding raw spaces or Markdown/URL-sensitive path characters.\n\n### Filesystem robustness\n\n#### `CCW-016` — Treat directory cleanup as best-effort, but authoritative data as strict\n\nFor tool-owned disposable directories, use a shared bounded-retry deletion method, tolerate empty leftovers from temporary filesystem locks, and retry later. Never follow links or remove unknown files; fail on missing or corrupt authoritative data. Follow the detailed method in `docs/filesystem-cleanup.md`.\n\n### Proportional verification\n\n#### `CCW-004` — Batch related edits before expensive final verification\n\nFor one coherent correction block, make the related authoring/code changes and run proportionate focused checks first; do not repeat the project's most expensive generated-output, integration, packaging, or full verification cycle after every micro-edit.\n\n#### `CCW-009` — Use owner-approved Fast Track blocks without weakening the final gate\n\nWhen the project owner explicitly approves a coherent implementation scope and says intermediate product review is unnecessary, mark the Fast Track as active in the durable PLAN with its scope and exit condition, keep recovery checkpoints and focused verification inside bounded work blocks, and defer repeated PR-description polish, full CI, generated-output regeneration, and other review ceremony until the coherent review candidate. When the Fast Track ends, record that closure before returning to ordinary review cadence.\n\n#### `CCW-005` — Require exact-head green verification at the merge gate, not the first review gate\n\nA coherent development block may be presented for project-owner review while understood and disclosed CI failures or generated drift remain. After explicit project-owner approval and before merging, require the exact current head to pass the project's complete merge-gate verification, including zero generated drift when generated canonical output is part of the project contract.\n\n#### `CCW-013` — Prefer editable installs for repeated owner testing\n\nWhen actively testing an installable Python tool from a development checkout, prefer one editable install (`uv tool install --editable .`) and pull subsequent revisions with Git rather than reinstalling each version, when the environment supports it.\n\n#### `CCW-014` — Expose development provenance without micro-bumping releases\n\nWhen an executable tool is tested from a changing Git checkout, keep its release version stable until a real release/version boundary, but make runtime version output identify the current VCS state with the branch/ref when available, commit identity, and dirty state. Treat the commit identity as authoritative and the branch/ref as human orientation; release artifacts without checkout metadata still report the canonical release version.\n\n### Human review gate\n\n#### `CCW-011` — Expand change scope explicitly\n\nApplicable Context constrains a task; it does not silently expand its writable scope.\n\n#### `CCW-006` — Do not merge without explicit project-owner approval\n\nKeep a review PR or equivalent change set open until the project owner explicitly approves the reviewed result.\n\n### Accepted baseline\n\n#### `CCW-008` — Close the post-merge baseline checkpoint before new development\n\nAfter a reviewed change is successfully merged into the accepted branch, reconcile the durable repository state that records the accepted baseline before starting the next coherent development block. Record the merge outcome in `PLAN.md`, update `STATE.md` or equivalent current-state documentation, and refresh README/CHANGELOG or review-status wording made stale by the merge when applicable.\n\n## Local Rules\n\n### Development infrastructure\n\n#### `GH-001` — Use GitHub development objects\n\nManage workflow Issues, Pull Requests, reviews, checks/CI status, and merge state in the project's GitHub repository. Branches and commits remain ordinary Git objects; when a capable local harness is available, edit and test the local working tree directly rather than treating GitHub file APIs as a substitute filesystem.\n\n## Topics from Development Workflow\n\n### Executing a development block\n\nWhen planning, resuming, checkpointing, reviewing, testing, finalizing, merging, or closing the accepted baseline for a coherent development block:\n\n**Required**\n\n- [`CONTEXT/references/ne68be75ed7bf392/docs/change-workflow.md`](CONTEXT/references/ne68be75ed7bf392/docs/change-workflow.md)\n\n### Implementing executable version identity\n\nWhen adding or changing `--version`, package version lookup, or Git checkout provenance for an executable Python tool:\n\n**Required**\n\n- [`CONTEXT/references/ne68be75ed7bf392/docs/version-provenance-python.md`](CONTEXT/references/ne68be75ed7bf392/docs/version-provenance-python.md)\n\n### Resilient filesystem cleanup\n\nWhen implementing, modifying, reviewing, or troubleshooting deletion of generated or temporary files and directories on Windows, WSL or Linux:\n\n**Required**\n\n- [`CONTEXT/references/ne68be75ed7bf392/docs/filesystem-cleanup.md`](CONTEXT/references/ne68be75ed7bf392/docs/filesystem-cleanup.md)\n",
      "digests": {
        "normalized": "a9340895196dda1ef699240a31034fb65496a131561bd8a97ee60e9d8a2fc3a2",
        "package": "d47864233115d029523dadf6d27ee5d9367e23eb4ad4ccde53d5eab02d3d6d6d"
      },
      "imports": [
        {
          "id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
          "name": "Development Workflow",
          "normalized_digest": "1076c1f49996c5e253610a3ae2f1a860b495a02ade6100b4237e41ef2933cda5",
          "package_digest": "1a564962bf4bb831e397809503b4208189ce775bb5f2e1f99be6cdc7f27ef1d5",
          "version": "0.3.8-draft",
          "why": null
        }
      ],
      "sources": [
        {
          "id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
          "name": "Development Workflow",
          "normalized_digest": "1076c1f49996c5e253610a3ae2f1a860b495a02ade6100b4237e41ef2933cda5",
          "package_digest": "1a564962bf4bb831e397809503b4208189ce775bb5f2e1f99be6cdc7f27ef1d5",
          "relationship": "parent",
          "version": "0.3.8-draft",
          "why": null
        }
      ],
      "removed": [],
      "changes": [],
      "external": true
    },
    {
      "id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "title": "Development Workflow",
      "revision": "0.3.8-draft",
      "alias": "DW",
      "path": "External · accepted inherited material",
      "sourcePath": ".context/versions/dbdfd1055f0f7f14/.context/package.json",
      "raw": "Standalone authoring source not present in this fixture. Exact inherited rules and topics from accepted GitHub carrier below.",
      "digests": {
        "normalized": "1076c1f49996c5e253610a3ae2f1a860b495a02ade6100b4237e41ef2933cda5",
        "package": "1a564962bf4bb831e397809503b4208189ce775bb5f2e1f99be6cdc7f27ef1d5"
      },
      "sources": [],
      "external": true
    }
  ],
  "rules": [
    {
      "group": "Recoverable planning",
      "id": "CCW-010",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "Before implementation, framework-context, or substantial documentation changes, ensure an Issue records why the change exists; it may be brief.",
      "title": "Back every change with an Issue",
      "why": "Repository history should show the reason without reconstructing chat history."
    },
    {
      "group": "Recoverable planning",
      "id": "CCW-001",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "Before starting a new coherent development block, record a short purpose and checklist in the project's durable planning surface; use `PLAN.md` when the project follows this workflow convention.",
      "title": "Plan a coherent change block before editing",
      "why": "Repository state must explain what work is in progress even if the chat, model session, or tool run disappears."
    },
    {
      "group": "Recoverable planning",
      "id": "CCW-002",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "When a listed step is actually complete, mark its `PLAN.md` checkbox `[x]` immediately rather than reconstructing completion at the end of a long session.",
      "title": "Checkpoint completed plan items immediately",
      "why": "Immediate checkpoints turn PLAN into a reliable recovery ledger instead of requiring plan archaeology after an interruption."
    },
    {
      "group": "Recoverable planning",
      "id": "CCW-003",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "Put decisions, active constraints, accepted state, and next steps needed to resume work in repository documentation such as `PLAN.md`, `STATE.md`, or the project's equivalent rather than relying on chat history or model memory.",
      "title": "Keep recovery-critical knowledge in the repository",
      "why": "Long conversations and agent sessions are transient; the repository is the durable shared recovery point for humans and tools."
    },
    {
      "group": "Recoverable planning",
      "id": "CCW-007",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "When the project owner resumes work after a short conversational interruption, explicitly says to continue, and reports no intervening repository changes, continue from the last established branch/PR state unless a repository operation gives evidence that it changed. Do not spend a new work cycle re-checking already established repository facts merely to prove that nothing happened.",
      "title": "Resume recent explicit continuation without re-proving unchanged state",
      "why": "In a controlled single-owner workflow, repeated defensive re-verification consumes the useful working window without adding evidence. Any stated or observed intervening change still invalidates this assumption."
    },
    {
      "group": "Transparent machine semantics",
      "id": "CCW-012",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "When Markdown is also parsed, compiled, extracted, or otherwise given machine-significant meaning, every field or wording whose value affects machine semantics must live in an explicitly marked machine structure rather than being inferred from ordinary presentation prose. Keep that machine significance recognizable in rendered and review surfaces; rendering may style or summarize the control structure, but must not make the machine/human boundary indistinguishable.",
      "title": "Mark machine-significant Markdown explicitly",
      "why": "Humans must be able to tell which Markdown is freely editable presentation and which content participates in operational semantics; hidden parser contracts turn harmless-looking prose edits into surprising behavior."
    },
    {
      "group": "Transparent machine semantics",
      "id": "CCW-015",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "When writing Markdown links to repository-local files or directories, keep the real filesystem path as the semantic source of truth but percent-encode the Markdown link destination as a URI path instead of embedding raw spaces or Markdown/URL-sensitive path characters.",
      "title": "Render repository-local Markdown links URL-safely",
      "why": "Valid repository filenames can contain spaces, `#`, `%`, parentheses and other characters that Markdown consumers parse differently; URL-safe link destinations keep links portable across IDEs, GitHub and other renderers without forcing artificial filename restrictions."
    },
    {
      "group": "Filesystem robustness",
      "id": "CCW-016",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "For tool-owned disposable directories, use a shared bounded-retry deletion method, tolerate empty leftovers from temporary filesystem locks, and retry later. Never follow links or remove unknown files; fail on missing or corrupt authoritative data. Follow the detailed method in `docs/filesystem-cleanup.md`.",
      "title": "Treat directory cleanup as best-effort, but authoritative data as strict",
      "why": "Windows antivirus/indexers and other concurrent processes can outlive a cleanup attempt. One transient lock must not break a later unrelated build, but cleanup tolerance must never hide lost project data."
    },
    {
      "group": "Proportional verification",
      "id": "CCW-004",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "For one coherent correction block, make the related authoring/code changes and run proportionate focused checks first; do not repeat the project's most expensive generated-output, integration, packaging, or full verification cycle after every micro-edit.",
      "title": "Batch related edits before expensive final verification",
      "why": "Final verification is valuable, but repeating it on superseded intermediate heads adds ceremony without increasing confidence in the candidate that will actually be reviewed or merged."
    },
    {
      "group": "Proportional verification",
      "id": "CCW-009",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "When the project owner explicitly approves a coherent implementation scope and says intermediate product review is unnecessary, mark the Fast Track as active in the durable PLAN with its scope and exit condition, keep recovery checkpoints and focused verification inside bounded work blocks, and defer repeated PR-description polish, full CI, generated-output regeneration, and other review ceremony until the coherent review candidate. When the Fast Track ends, record that closure before returning to ordinary review cadence.",
      "title": "Use owner-approved Fast Track blocks without weakening the final gate",
      "why": "Explicit delegation can remove intermediate coordination cost without sacrificing recoverability. Visible start/scope/exit/closure boundaries prevent a long single-worker Fast Track from becoming undocumented process state, while final human review and exact-head merge verification remain unchanged."
    },
    {
      "group": "Proportional verification",
      "id": "CCW-005",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "A coherent development block may be presented for project-owner review while understood and disclosed CI failures or generated drift remain. After explicit project-owner approval and before merging, require the exact current head to pass the project's complete merge-gate verification, including zero generated drift when generated canonical output is part of the project contract.",
      "title": "Require exact-head green verification at the merge gate, not the first review gate",
      "why": "Human review should happen before spending finalization effort on a candidate that may still change, while the accepted branch remains protected by a strict reproducibility gate."
    },
    {
      "group": "Proportional verification",
      "id": "CCW-013",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "When actively testing an installable Python tool from a development checkout, prefer one editable install (`uv tool install --editable .`) and pull subsequent revisions with Git rather than reinstalling each version, when the environment supports it.",
      "title": "Prefer editable installs for repeated owner testing",
      "why": "This keeps the owner-test loop short and makes the tested command follow the current checkout."
    },
    {
      "group": "Proportional verification",
      "id": "CCW-014",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "When an executable tool is tested from a changing Git checkout, keep its release version stable until a real release/version boundary, but make runtime version output identify the current VCS state with the branch/ref when available, commit identity, and dirty state. Treat the commit identity as authoritative and the branch/ref as human orientation; release artifacts without checkout metadata still report the canonical release version.",
      "title": "Expose development provenance without micro-bumping releases",
      "why": "Humans and agents must be able to distinguish different development code behind the same release baseline without turning every branch, documentation edit, or review iteration into release-version ceremony."
    },
    {
      "group": "Human review gate",
      "id": "CCW-011",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "Applicable Context constrains a task; it does not silently expand its writable scope.",
      "title": "Expand change scope explicitly",
      "why": "A local task must not acquire wider impact merely because broader Context was loaded."
    },
    {
      "group": "Human review gate",
      "id": "CCW-006",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "Keep a review PR or equivalent change set open until the project owner explicitly approves the reviewed result.",
      "title": "Do not merge without explicit project-owner approval",
      "why": "Green automation proves only the properties it checks; it does not prove that the product, architecture, or documentation is acceptable to its human owner."
    },
    {
      "group": "Accepted baseline",
      "id": "CCW-008",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "After a reviewed change is successfully merged into the accepted branch, reconcile the durable repository state that records the accepted baseline before starting the next coherent development block. Record the merge outcome in `PLAN.md`, update `STATE.md` or equivalent current-state documentation, and refresh README/CHANGELOG or review-status wording made stale by the merge when applicable.",
      "title": "Close the post-merge baseline checkpoint before new development",
      "why": "The merge itself creates project facts after the merge candidate was frozen. Without a post-merge checkpoint, the accepted code can be correct while recovery documentation still describes the pre-merge state."
    },
    {
      "group": "Development infrastructure",
      "id": "GH-001",
      "modifications": [],
      "origin_node_id": "ccf4d7ee-4db1-4110-9ddc-5d70c69cf2bc",
      "origin_node_name": "GitHub",
      "statement": "Manage workflow Issues, Pull Requests, reviews, checks/CI status, and merge state in the project's GitHub repository. Branches and commits remain ordinary Git objects; when a capable local harness is available, edit and test the local working tree directly rather than treating GitHub file APIs as a substitute filesystem.",
      "title": "Use GitHub development objects",
      "why": "The workflow should use standard GitHub semantics and tools while local code work stays local when possible."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-B97F676A25A3",
      "modifications": [],
      "origin_node_id": "e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08",
      "origin_node_name": "Llama Dispatcher",
      "statement": "Maintain each configuration fact once in the layer that owns it; do not put engine flags in profiles, model paths in engine files, or duplicate model sampling defaults. Shared instance configuration must not duplicate operating-system-specific runtime paths; launchers should supply machine-local binary and model roots explicitly, with environment variables only as documented optional fallbacks. Backend-specific process environment such as GPU-selection variables belongs in the engine configuration and is applied by Dispatcher when it launches llama.cpp rather than being required in the caller's shell. Instance repositories under `instances/<name>/` are user-owned independent Git repositories: Dispatcher core ignores their contents and must not register or manage them as Git submodules.",
      "title": "Keep configuration in its owning layer",
      "why": "Clear ownership prevents conflicting configuration, repeated maintenance, and hidden ambient startup state."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-D855038AE157",
      "modifications": [],
      "origin_node_id": "e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08",
      "origin_node_name": "Llama Dispatcher",
      "statement": "Configuration is deep-merged in this order: model defaults, instance engine defaults, profile, ensemble model entry; ad-hoc llama.cpp CLI overrides have highest priority.",
      "title": "Configuration precedence",
      "why": "A deterministic precedence order makes the effective llama.cpp configuration predictable."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-BEC5C7AA7DF9",
      "modifications": [],
      "origin_node_id": "e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08",
      "origin_node_name": "Llama Dispatcher",
      "statement": "Manage dependencies with uv rather than direct pip, conda, or poetry commands, and run tests or project executions through uv run.",
      "title": "Use uv for project dependency and execution workflows",
      "why": "The project uses one dependency and execution workflow to keep environments consistent."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-B08B43994998",
      "modifications": [],
      "origin_node_id": "e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08",
      "origin_node_name": "Llama Dispatcher",
      "statement": "Strictly separate observed, declared, and unknown facts.",
      "title": "Separate observed, declared, and unknown facts",
      "why": "Implementation and documentation should not turn assumptions into asserted project facts."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-1C62845C8746",
      "modifications": [],
      "origin_node_id": "e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08",
      "origin_node_name": "Llama Dispatcher",
      "statement": "Configuration describes intent; code implements it, never the other way around.",
      "title": "Configuration states intent",
      "why": "Runtime transformation should follow explicit configuration instead of hidden code-side policy."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-55B57FDB7635",
      "modifications": [],
      "origin_node_id": "e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08",
      "origin_node_name": "Llama Dispatcher",
      "statement": "Prefer small, understandable changes.",
      "title": "Prefer small understandable changes",
      "why": "Small coherent changes are easier to review, test, and reason about."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-CF84E4C6F53C",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Normalize parameter keys by removing leading dashes, replacing underscores with dashes, and mapping known shorthands or aliases to canonical long forms without leading dashes.",
      "title": "Canonicalize parameter names",
      "why": "One canonical representation prevents silent mismatches across defaults, profiles, ensembles, CLI input, and telemetry."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-984989C18F45",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Add new llama.cpp parameters to PARAM_MAPPING in dispatcher.py when shorthand or spelling canonicalization is required.",
      "title": "Register new llama.cpp parameters",
      "why": "The mapping is the explicit source for translating accepted aliases into canonical parameter names."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-A289C8E1C079",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "For parameters configured by the selected alias, Dispatcher policy overwrites client values; request parameters not managed by that alias pass through unchanged.",
      "title": "Dispatcher policy overrides managed client values",
      "why": "Central configuration must be authoritative without blocking unrelated OpenAI-compatible or future llama.cpp request fields."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-011D1E449CE4",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "When chat_template_kwargs is configured for an alias, replace the client object with the configured object rather than recursively merging it.",
      "title": "Replace chat_template_kwargs as one policy value",
      "why": "The runtime treats chat_template_kwargs as one Dispatcher policy value."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-42B7C96FD895",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Preserve client intent before transformation and log the request resolution and effective values after policy enforcement and optional target remapping.",
      "title": "Preserve and log request transformation",
      "why": "Telemetry must show both what the client requested and what llama.cpp actually received."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-31FE7C306176",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Exclude messages, prompt, and input from proxy parameter snapshots while retaining request control parameters.",
      "title": "Do not duplicate prompt content in proxy telemetry",
      "why": "Telemetry should capture request controls without duplicating conversation or prompt content."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-0683CD8DD4E6",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "In ensemble operation, clients must connect to the Dispatcher proxy rather than directly to the internal llama.cpp server.",
      "title": "Clients must use the Dispatcher proxy",
      "why": "Direct llama.cpp access bypasses virtual aliases, Dispatcher parameter injection, alias remapping, and proxy telemetry."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-E8D9548EEF1A",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Do not modify an execution_runs record after it has been written.",
      "title": "Execution runs are immutable historical headers",
      "why": "execution_runs is the historical run header."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-A55465DE0A77",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Record exactly one serve_model_instance even in Single Profile Mode.",
      "title": "Record a runtime model instance in every mode",
      "why": "Evaluations remain homogeneous between single-profile and ensemble modes."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-4C56740CAE0C",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Validate external FastAPI endpoint payloads with Pydantic models or explicit validation.",
      "title": "Validate FastAPI payloads",
      "why": "External request data must be checked before it enters orchestration logic."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-D8F736F7E29E",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Do not use blocking calls such as time.sleep or subprocess.run in the orchestrator; start subprocesses and consume their logs asynchronously.",
      "title": "Keep orchestration non-blocking",
      "why": "Blocking calls would stall the asynchronous service."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-7C2D6BDA8E2A",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "metrics_bench.speed_error is mandatory.",
      "title": "Benchmark speed error is mandatory",
      "why": "Benchmark measurements should carry their uncertainty."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-1E18D00C3698",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "metrics_eval.perplexity_error is mandatory where available.",
      "title": "Perplexity error is mandatory when available",
      "why": "Evaluation measurements should carry their uncertainty when it can be computed."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-21DD5242E6FD",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Do not record a measurement without an error value when repetitions are available.",
      "title": "Repeated measurements require an error value",
      "why": "Repeated measurements provide the information needed to report uncertainty."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-F1D506B24D9F",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Make new features testable first with --compile-only or /debug/preview where applicable.",
      "title": "Make new behavior previewable before full operation",
      "why": "Configuration and request transformations should be inspectable before a full runtime path is exercised."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-67CE0D860DA2",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "For schema evolution, avoid destructive updates to existing measurement data, use PRAGMA user_version, and map migrations in a controlled manner in database_manager.py.",
      "title": "Future schema evolution safeguards",
      "why": "Measurement history must remain trustworthy across future schema changes."
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-1BE2684D2D39",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Store parameter names in canonical dashed form in the database, but write OpenAI-compatible request JSON keys with underscores when forwarding to llama.cpp.",
      "title": "Store canonical DB keys and OpenAI JSON keys",
      "why": "Internal canonicalization and the external OpenAI-compatible API use different naming conventions."
    }
  ],
  "topics": [
    {
      "condition": "When planning, resuming, checkpointing, reviewing, testing, finalizing, merging, or closing the accepted baseline for a coherent development block:",
      "id": "CCW-TOPIC-CHANGE-WORKFLOW",
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "targets": [
        {
          "intent": "required",
          "kind": "resource",
          "locator": "CONTEXT/references/ne68be75ed7bf392/docs/change-workflow.md",
          "resource_id": "RESOURCE-AF854839DFA0"
        }
      ],
      "title": "Executing a development block"
    },
    {
      "condition": "When adding or changing `--version`, package version lookup, or Git checkout provenance for an executable Python tool:",
      "id": "CCW-TOPIC-VERSION-PROVENANCE",
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "targets": [
        {
          "intent": "required",
          "kind": "resource",
          "locator": "CONTEXT/references/ne68be75ed7bf392/docs/version-provenance-python.md",
          "resource_id": "RESOURCE-7C6F7E4D126B"
        }
      ],
      "title": "Implementing executable version identity"
    },
    {
      "condition": "When implementing, modifying, reviewing, or troubleshooting deletion of generated or temporary files and directories on Windows, WSL or Linux:",
      "id": "CCW-TOPIC-FILESYSTEM-CLEANUP",
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "targets": [
        {
          "intent": "required",
          "kind": "resource",
          "locator": "CONTEXT/references/ne68be75ed7bf392/docs/filesystem-cleanup.md",
          "resource_id": "RESOURCE-CCW-FS-001"
        }
      ],
      "title": "Resilient filesystem cleanup"
    },
    {
      "condition": "When operating or troubleshooting Dispatcher serve/bench/eval commands, debug endpoints, CLI overrides, database views, or detailed parameter naming, consult the README operating reference.",
      "id": "ONB-5CDAC841D567",
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "targets": [
        {
          "intent": "required",
          "kind": "resource",
          "locator": "CONTEXT/references/n7a3bd8b0815855d/README.md",
          "resource_id": "RESOURCE-170CDF801AB6"
        }
      ],
      "title": "Dispatcher operating reference"
    }
  ],
  "resources": [
    {
      "path": "src/CONTEXT/references/n7a3bd8b0815855d/README.md",
      "owner": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "target": {
        "intent": "required",
        "kind": "resource",
        "locator": "CONTEXT/references/n7a3bd8b0815855d/README.md",
        "resource_id": "RESOURCE-170CDF801AB6"
      },
      "sha": "9c3f60c329c32126ef07d3d0714dbaf18d8087283c59eb038f31ce9cd1d5d09f"
    },
    {
      "path": ".context/versions/dbdfd1055f0f7f14/CONTEXT/references/ne68be75ed7bf392/docs/change-workflow.md",
      "owner": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "target": {
        "intent": "required",
        "kind": "resource",
        "locator": "CONTEXT/references/ne68be75ed7bf392/docs/change-workflow.md",
        "resource_id": "RESOURCE-AF854839DFA0"
      },
      "sha": "21ac62e2449effee4c2172ba02438c2f5093c9dc7e0235684fcb78801b851060"
    },
    {
      "path": ".context/versions/dbdfd1055f0f7f14/CONTEXT/references/ne68be75ed7bf392/docs/version-provenance-python.md",
      "owner": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "target": {
        "intent": "required",
        "kind": "resource",
        "locator": "CONTEXT/references/ne68be75ed7bf392/docs/version-provenance-python.md",
        "resource_id": "RESOURCE-7C6F7E4D126B"
      },
      "sha": "124440f4a2ed17d7bfbf265ac2936fa38695e6699069acc94f19f38a92b4351f"
    },
    {
      "path": ".context/versions/dbdfd1055f0f7f14/CONTEXT/references/ne68be75ed7bf392/docs/filesystem-cleanup.md",
      "owner": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "target": {
        "intent": "required",
        "kind": "resource",
        "locator": "CONTEXT/references/ne68be75ed7bf392/docs/filesystem-cleanup.md",
        "resource_id": "RESOURCE-CCW-FS-001"
      },
      "sha": "d4a218e41916fe83ffd2345744a0843cffd9c52ad7ba014d7f0fd1bb8889c9da"
    }
  ],
  "files": [
    {
      "path": ".editorconfig",
      "kind": "File",
      "sha": "921dcc9e6a29fbc04e41cf8f945c88fbc99cfc26"
    },
    {
      "path": ".goosehints",
      "kind": "File",
      "sha": "c3265a13a0efc7ef89f480b59ebed0a8a7b0f198"
    },
    {
      "path": ".python-version",
      "kind": "File",
      "sha": "e4fba2183587225f216eeada4c78dfab6b2e65f5"
    },
    {
      "path": "AGENTS.md",
      "kind": "File",
      "sha": "a594f4aea213d07d39771c99e8b9f293f33e825f"
    },
    {
      "path": "CONTEXT-format.md",
      "kind": "File",
      "sha": "a5d1a85b43cab11aee3b9c69654a0c5628e88b6a"
    },
    {
      "path": "CONTEXT.md",
      "kind": "File",
      "sha": "3fa7723361f79e1c2fda8356ce4890198ec35905"
    },
    {
      "path": "CONTEXT.src.md",
      "kind": "File",
      "sha": "80463e66b998b3ec2bf47b08ee57f1176da35962"
    },
    {
      "path": "CONTRIBUTING.md",
      "kind": "File",
      "sha": "89dd791e56c9b50a58211783fadd47a23d931849"
    },
    {
      "path": "LICENSE",
      "kind": "File",
      "sha": "a19722f0187b406c92b295acacc01dfdde281406"
    },
    {
      "path": "PLAN.md",
      "kind": "File",
      "sha": "25e0aa44f1a0c95205782d0a33bfe3365fc93dc1"
    },
    {
      "path": "README.md",
      "kind": "File",
      "sha": "402592bc2ba1661c8de50b0ed4af0689db17db24"
    },
    {
      "path": "STATE.md",
      "kind": "File",
      "sha": "1ceff5b2b4b23f2f37acd0eaa7c086e07c39c090"
    },
    {
      "path": "contextcanon.yaml",
      "kind": "File",
      "sha": "a1c98e71ea810823d56b4f27989795c694ca0f42"
    },
    {
      "path": "data",
      "kind": "Folder",
      "sha": "dbdfc64efa711d6bbe15d8ea8b7d62f130dab967"
    },
    {
      "path": "data/metrics.db",
      "kind": "File",
      "sha": "96296e6031fb9460e35b564bd6dfaf0369b5c2ca"
    },
    {
      "path": "data/metrics_v2.db",
      "kind": "File",
      "sha": "dfa403924c86df1c12a0132eacc1eb19f11d299d"
    },
    {
      "path": "data/metrics_v3.db",
      "kind": "File",
      "sha": "c8d1597f8a8518139b90f5a65ab68c9307787d91"
    },
    {
      "path": "data/open_webui_context-king_preset.json",
      "kind": "File",
      "sha": "fbe95f5d2130c5446659bab1bfdc05a0f2854f49"
    },
    {
      "path": "data/open_webui_preset.json",
      "kind": "File",
      "sha": "59e727a035c4742309793a6a86aed42f07969262"
    },
    {
      "path": "data/open_webui_uncensored_preset.json",
      "kind": "File",
      "sha": "efeead531734b9a4e0b30958d84d3529fe0a7713"
    },
    {
      "path": "data/open_webui_workhorse_preset.json",
      "kind": "File",
      "sha": "19d587b55f82ca0341623a50b88709f6e4049317"
    },
    {
      "path": "data/resultate.txt",
      "kind": "File",
      "sha": "550b660c7af00c156278a9ec07c73bde02638a42"
    },
    {
      "path": "data/wikitext-2-raw.txt",
      "kind": "File",
      "sha": "d9d791581935032220e10e28a04cfbd6460b72f5"
    },
    {
      "path": "data/wikitext-mini.txt",
      "kind": "File",
      "sha": "959290e0f5f0c7f5c0eff145e408317d50bccf27"
    },
    {
      "path": "defaults",
      "kind": "Folder",
      "sha": "19b1ee4a111e49fefc6d4b39302e3c735bf979dc"
    },
    {
      "path": "defaults/CONTEXT-format.md",
      "kind": "File",
      "sha": "a5d1a85b43cab11aee3b9c69654a0c5628e88b6a"
    },
    {
      "path": "defaults/CONTEXT.md",
      "kind": "File",
      "sha": "6611a0aefeef9937d61bb58ff837dd1c567c26e5"
    },
    {
      "path": "defaults/CONTEXT.src.md",
      "kind": "File",
      "sha": "977e39b948a6f2389e33d31a6e3a5fc6e3f0b735"
    },
    {
      "path": "defaults/README.md",
      "kind": "File",
      "sha": "1e1ebd2571cb9391300b9a46576bb5e832f04a09"
    },
    {
      "path": "defaults/engine-templates",
      "kind": "Folder",
      "sha": "c1fbe691c8ad713f49662ebb1d7603536e043e73"
    },
    {
      "path": "defaults/engine-templates/README.md",
      "kind": "File",
      "sha": "cbfc4ed41784138b5dd012a49f63aa4609b009b5"
    },
    {
      "path": "defaults/engine-templates/cuda.yaml",
      "kind": "File",
      "sha": "8029e3ebf702d068f5b4c781ecea022d33cf31ec"
    },
    {
      "path": "defaults/engine-templates/sycl.yaml",
      "kind": "File",
      "sha": "cf084f5f912faea2f72d4164fd76a8e59b6b7b91"
    },
    {
      "path": "defaults/engine-templates/vulkan.yaml",
      "kind": "File",
      "sha": "8de1d860eff1838a945083c11ce981a0e0703d00"
    },
    {
      "path": "defaults/gemma.yaml",
      "kind": "File",
      "sha": "4dd7b599ba7f430fe53319ed49f5b169ca372182"
    },
    {
      "path": "defaults/llama.yaml",
      "kind": "File",
      "sha": "ac03da1465b9ed015a437f68a6358ef03598f764"
    },
    {
      "path": "defaults/qwen.yaml",
      "kind": "File",
      "sha": "e38bc2ccec44012b0eda0437cbc4eff778660762"
    },
    {
      "path": "docs",
      "kind": "Folder",
      "sha": "6d87636158526d519909d2534fb1c63cd7fc1cb7"
    },
    {
      "path": "docs/S00-regression-baseline.md",
      "kind": "File",
      "sha": "5db64fa0539e60f7bb8f79c356ffc169421bcb50"
    },
    {
      "path": "docs/S01-backend-boundary.md",
      "kind": "File",
      "sha": "b3456d2d2f69450b13bd01b16d9e8497c230e675"
    },
    {
      "path": "docs/S02-client-identities.md",
      "kind": "File",
      "sha": "c9ded06fa3389b425b23927b3a1002c3ed60bda4"
    },
    {
      "path": "docs/S02-quickstart.md",
      "kind": "File",
      "sha": "43d190cd718eb37cb17b6adf6f7ff6556b573be0"
    },
    {
      "path": "docs/S03-strata-attach.md",
      "kind": "File",
      "sha": "f2fd6e9522dfaa940a93c97d36d62d2bd419507a"
    },
    {
      "path": "docs/S04-provenance.md",
      "kind": "File",
      "sha": "3e940cc293cd456278251ff8c3e952d7db4af303"
    },
    {
      "path": "docs/legacy-instance-staging.md",
      "kind": "File",
      "sha": "d5f3bc426bd0d158fe59f531f7679df6272083e5"
    },
    {
      "path": "docs/runtime-ownership-contract.md",
      "kind": "File",
      "sha": "1f4154162d34ebd1c40893bcba128d36d8cee6c0"
    },
    {
      "path": "examples",
      "kind": "Folder",
      "sha": "07b38ea29d61dbebddebd0aaf9aa7be7fcebfe51"
    },
    {
      "path": "examples/s03-role-aliases.json",
      "kind": "File",
      "sha": "70e3195886398f439532afc6100101013ef8a4fd"
    },
    {
      "path": "instances",
      "kind": "Folder",
      "sha": "c623c180fb895f55ae9453f52e44703d2309f4f0"
    },
    {
      "path": "pyproject.toml",
      "kind": "File",
      "sha": "a32098d8cf140c913b8db47bd95e852680898e0d"
    },
    {
      "path": "scripts",
      "kind": "Folder",
      "sha": "249134dfb3d117a51c80599b9affb6488444c908"
    },
    {
      "path": "scripts/Filesystem.ps1",
      "kind": "File",
      "sha": "4fb5ad1aa76bcddbacd5baaadb68ce8275dd653a"
    },
    {
      "path": "scripts/fs_cleanup.py",
      "kind": "File",
      "sha": "0922e656925aac351e8b01ff7c442212b3d9ff73"
    },
    {
      "path": "scripts/s00_provenance.py",
      "kind": "File",
      "sha": "ff71169f96bff3621ce97abb6c21c71f5f249c23"
    },
    {
      "path": "scripts/s00_verify.py",
      "kind": "File",
      "sha": "102324bb0a72b80c477dc0504b1f542b8a9cd051"
    },
    {
      "path": "scripts/s02_verify.py",
      "kind": "File",
      "sha": "4be677a2d1f871f45a6d323141e4b82b740e4f9c"
    },
    {
      "path": "scripts/s03_caddy_gateway.ps1",
      "kind": "File",
      "sha": "a1b52a99a323898996d0271dbcb8e52cadd3dc9a"
    },
    {
      "path": "scripts/s03_caddy_s02_stage.ps1",
      "kind": "File",
      "sha": "2feca745fa5dc1598b9557f2f5fe1b1a1794f535"
    },
    {
      "path": "scripts/s03_client_registry.ps1",
      "kind": "File",
      "sha": "29f481197976258821a2d2c8791cc361ad15ce45"
    },
    {
      "path": "scripts/s03_live_smoke.py",
      "kind": "File",
      "sha": "102b68072503ed2a7762e1fcfad8cdaeae34d915"
    },
    {
      "path": "scripts/s03_role_aliases.ps1",
      "kind": "File",
      "sha": "07e26085763e57bb968f3782f593d901e76e129c"
    },
    {
      "path": "scripts/s03_speedy_gateway.ps1",
      "kind": "File",
      "sha": "9271f4690311222beda048c97f1fab519f74233c"
    },
    {
      "path": "scripts/s03_speedy_smoke.ps1",
      "kind": "File",
      "sha": "f363fbbfd42fdf35a10c35bc375cbe134a0bcf66"
    },
    {
      "path": "scripts/s04_review_migration.py",
      "kind": "File",
      "sha": "c7009c0c08102badfe13c81fa32bc5646b0adc83"
    },
    {
      "path": "scripts/stage_legacy_instance.py",
      "kind": "File",
      "sha": "14685f28731ee61c227886cf2ba5abb0c1716541"
    },
    {
      "path": "src",
      "kind": "Folder",
      "sha": "4b47fd8f632d1435e31bfa80b091a93fda4c1c78"
    },
    {
      "path": "src/CONTEXT-format.md",
      "kind": "File",
      "sha": "a5d1a85b43cab11aee3b9c69654a0c5628e88b6a"
    },
    {
      "path": "src/CONTEXT.md",
      "kind": "File",
      "sha": "745287d1857651ee7f3bd87421dbb63401c923b5"
    },
    {
      "path": "src/CONTEXT.src.md",
      "kind": "File",
      "sha": "4e6178aa55474fb837fa61f7b2549b6ef7e15d8d"
    },
    {
      "path": "src/Download_wikitext.py",
      "kind": "File",
      "sha": "3d4a495748fe4435623ccc56fb004e4b7a69ae7c"
    },
    {
      "path": "src/README.md",
      "kind": "File",
      "sha": "c14c450a12cd740c67eb4f28ab0510c2acdf7e28"
    },
    {
      "path": "src/client_policy.py",
      "kind": "File",
      "sha": "4ce852868e9cf4e3aa31556bb47abae6757cca8b"
    },
    {
      "path": "src/database_manager.py",
      "kind": "File",
      "sha": "ad78fc7e355561082f11710f8fda1b271c0e600a"
    },
    {
      "path": "src/dispatcher.py",
      "kind": "File",
      "sha": "057a8999007b002cb2d20b5244e10224744192f7"
    },
    {
      "path": "src/dispatcher_core.py",
      "kind": "File",
      "sha": "9a684c259efb603566513e6692482871d6804457"
    },
    {
      "path": "src/engine_environment.py",
      "kind": "File",
      "sha": "10dc7d59793f1ae3e5caca416c6c8ae030b0e16c"
    },
    {
      "path": "src/inference_backend.py",
      "kind": "File",
      "sha": "b12ab0a29243c9e54d91ac4f9f79982c6c67ae70"
    },
    {
      "path": "src/init_db.sql",
      "kind": "File",
      "sha": "ecb782bfe6b0b6fcafc136a8f03e179599151ec1"
    },
    {
      "path": "src/provenance_schema.sql",
      "kind": "File",
      "sha": "e2f22a4ef97a4b5090d16c2f2421f67651ff6795"
    },
    {
      "path": "src/runtime_paths.py",
      "kind": "File",
      "sha": "af4d171643d88f8a208dd4d1f138199ccbb04975"
    },
    {
      "path": "src/strata_attach.py",
      "kind": "File",
      "sha": "95f2f1fe6632209504d5ca71df4f5842fb51a45c"
    },
    {
      "path": "tests",
      "kind": "Folder",
      "sha": "213ea75fe67edf8657800c41e1e9d881c164c4a7"
    },
    {
      "path": "tests/_sqlite_test_support.py",
      "kind": "File",
      "sha": "082432d107682e754990c8ddba407a7e67e7e955"
    },
    {
      "path": "tests/s03_caddy_s02_stage.ps1",
      "kind": "File",
      "sha": "7232b9811927ba6c4a26802b243726e43c061d48"
    },
    {
      "path": "tests/s03_cleanup.ps1",
      "kind": "File",
      "sha": "7dbe212dd1f69aefb8ad2d02dadee49385a5b78f"
    },
    {
      "path": "tests/s03_multiclient_registry.ps1",
      "kind": "File",
      "sha": "fab51247b0ea6da93a76609b12811bd537fb5ac7"
    },
    {
      "path": "tests/s03_role_aliases.ps1",
      "kind": "File",
      "sha": "f017ceb76f1ade3516afe4afa062745665479772"
    },
    {
      "path": "tests/test_engine_environment.py",
      "kind": "File",
      "sha": "f0b7a2e5d3cd7fb9aa4c272e24bf9600a5994eaf"
    },
    {
      "path": "tests/test_fs_cleanup.py",
      "kind": "File",
      "sha": "839d6f23a37af925ad48c4f93042039de94c3163"
    },
    {
      "path": "tests/test_quiet_health.py",
      "kind": "File",
      "sha": "a5f920da4ac29adb06e8623bdfcc2f5bd46e8923"
    },
    {
      "path": "tests/test_runtime_paths.py",
      "kind": "File",
      "sha": "8e65196d5af8e724277628493c92940e329e3893"
    },
    {
      "path": "tests/test_runtime_provenance.py",
      "kind": "File",
      "sha": "ed91a3569dab8de1d2c696995e041330342c08a7"
    },
    {
      "path": "tests/test_s00_compiler.py",
      "kind": "File",
      "sha": "b992a4ed6439586284f9977a79ad32cfcf0a23fa"
    },
    {
      "path": "tests/test_s00_database_lifecycle.py",
      "kind": "File",
      "sha": "c6d5e53c3d09a2477379a55fe375edd26bdc7af8"
    },
    {
      "path": "tests/test_s00_live_runner.py",
      "kind": "File",
      "sha": "8112118ac9315fea974ef2e1bc6e5f1dc0846511"
    },
    {
      "path": "tests/test_s00_provenance.py",
      "kind": "File",
      "sha": "5f9e1eded1f786e67facbbc558086d5500499eb6"
    },
    {
      "path": "tests/test_s00_proxy.py",
      "kind": "File",
      "sha": "5bd7cd1f00e02c0794589548cbe8cb0b491e05e4"
    },
    {
      "path": "tests/test_s01_backend_contract.py",
      "kind": "File",
      "sha": "2d7c12ea08c34e286440e5c9e6c6570bb7f1b46d"
    },
    {
      "path": "tests/test_s02_client_policy.py",
      "kind": "File",
      "sha": "ac75f21eb48979e78b35f112c993060e59bda6b9"
    },
    {
      "path": "tests/test_s02_runner.py",
      "kind": "File",
      "sha": "b3f15b368195e72055c3a28dcaf429a3520967fc"
    },
    {
      "path": "tests/test_s03_live_smoke.py",
      "kind": "File",
      "sha": "d6cfa65fb59e6fe8861bdca3f3e54808d093badc"
    },
    {
      "path": "tests/test_s03_strata_contract.py",
      "kind": "File",
      "sha": "f496cb771adf5cd194f13a67aca0a389262ba999"
    },
    {
      "path": "tests/test_s04_provenance.py",
      "kind": "File",
      "sha": "7c6808832ffe82efdf193cc371c3b459969d2fea"
    },
    {
      "path": "tests/test_stage_legacy_instance.py",
      "kind": "File",
      "sha": "fba0d101ceefccdc412ef4006ef0ce5a06936668"
    },
    {
      "path": "uv.lock",
      "kind": "File",
      "sha": "5542032cef30949e1ee851ddb595abe00334061c"
    }
  ],
  "coverage": [
    {
      "node": "Llama Dispatcher",
      "rules": 6,
      "topics": 0,
      "resources": 0,
      "source": "CONTEXT.src.md"
    },
    {
      "node": "Dispatcher Code",
      "rules": 17,
      "topics": 1,
      "resources": 1,
      "source": "src/CONTEXT.src.md"
    },
    {
      "node": "Defaults",
      "rules": 0,
      "topics": 0,
      "resources": 0,
      "source": "defaults/CONTEXT.src.md"
    },
    {
      "node": "GitHub",
      "rules": 1,
      "topics": 0,
      "resources": 0,
      "source": ".context/versions/dbdfd1055f0f7f14/CONTEXT.md"
    },
    {
      "node": "Development Workflow",
      "rules": 16,
      "topics": 3,
      "resources": 3,
      "source": ".context/versions/dbdfd1055f0f7f14/.context/package.json"
    }
  ],
  "limitations": [
    "DW standalone source unavailable in this snapshot; inherited exact accepted material from GitHub carrier; discovery beyond loaded graph unknown.",
    "Only selected artifact texts embedded. Tracked paths listed without private instances contents; generated directories hidden from filesystem view.",
    "Aliases illustrative; no inferred compliance. Full local source retained; package metadata preserves group, rule body, rationale, topic targets and provenance."
  ]
};
