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
      "external": false,
      "overview": [
        "Llama Dispatcher is an asynchronous orchestrator and OpenAI-compatible proxy for llama.cpp."
      ],
      "resourceOrigins": {
        "resources": [
          {
            "node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
            "path": "CONTEXT/references/ne68be75ed7bf392/docs/change-workflow.md",
            "repo_path": "nodes/library/development-workflow/docs/change-workflow.md"
          },
          {
            "node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
            "path": "CONTEXT/references/ne68be75ed7bf392/docs/filesystem-cleanup.md",
            "repo_path": "nodes/library/development-workflow/docs/filesystem-cleanup.md"
          },
          {
            "node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
            "path": "CONTEXT/references/ne68be75ed7bf392/docs/version-provenance-python.md",
            "repo_path": "nodes/library/development-workflow/docs/version-provenance-python.md"
          }
        ],
        "schema": "contextcanon/resource-origins/v1"
      }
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
      "external": false,
      "overview": [
        "Dispatcher code compiles profiles and ensembles into llama.cpp parameters, starts llama.cpp, and collects metrics.",
        "The Dispatcher proxy exposes configured model aliases to clients, enforces centrally configured request parameters, and forwards effective requests to llama.cpp.",
        "A proxy-only alias can target a real llama.cpp alias, rewrite the request model, and apply its own policy while sharing the same loaded model in VRAM.",
        "chat_template_kwargs is injected by the proxy into requests and is not written to the llama.cpp INI.",
        "Proxy handling distinguishes the client model alias, the resolved backing profile, and the effective target model sent to llama.cpp.",
        "Ensemble mode starts llama.cpp with the Dispatcher proxy; single-profile mode starts llama.cpp directly from one profile without router INI or proxy aliasing.",
        "An execution_run represents the main process.",
        "A serve_model_instance represents one effectively loaded model.",
        "metrics_serve refers to both the historical execution run and the specific loaded-model origin.",
        "The Dispatcher proxy is the observation point for original client request parameters; llama.cpp sees the already transformed request."
      ],
      "resourceOrigins": {
        "resources": [
          {
            "node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
            "path": "CONTEXT/references/n7a3bd8b0815855d/CONTEXT.md",
            "repo_path": "CONTEXT.md"
          },
          {
            "node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
            "path": "CONTEXT/references/n7a3bd8b0815855d/README.md",
            "repo_path": "README.md"
          },
          {
            "node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
            "path": "CONTEXT/references/ne68be75ed7bf392/docs/change-workflow.md",
            "repo_path": "nodes/library/development-workflow/docs/change-workflow.md"
          },
          {
            "node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
            "path": "CONTEXT/references/ne68be75ed7bf392/docs/filesystem-cleanup.md",
            "repo_path": "nodes/library/development-workflow/docs/filesystem-cleanup.md"
          },
          {
            "node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
            "path": "CONTEXT/references/ne68be75ed7bf392/docs/version-provenance-python.md",
            "repo_path": "nodes/library/development-workflow/docs/version-provenance-python.md"
          }
        ],
        "schema": "contextcanon/resource-origins/v1"
      }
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
      "external": false,
      "overview": [
        "Model defaults under defaults/<model>.yaml own hardware-agnostic sampling defaults.",
        "defaults/engine-templates/ contains copy/fallback templates; the Dispatcher does not use those templates directly when an instance-specific engine exists."
      ],
      "resourceOrigins": {
        "resources": [
          {
            "node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
            "path": "CONTEXT/references/ne68be75ed7bf392/docs/change-workflow.md",
            "repo_path": "nodes/library/development-workflow/docs/change-workflow.md"
          },
          {
            "node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
            "path": "CONTEXT/references/ne68be75ed7bf392/docs/filesystem-cleanup.md",
            "repo_path": "nodes/library/development-workflow/docs/filesystem-cleanup.md"
          },
          {
            "node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
            "path": "CONTEXT/references/ne68be75ed7bf392/docs/version-provenance-python.md",
            "repo_path": "nodes/library/development-workflow/docs/version-provenance-python.md"
          }
        ],
        "schema": "contextcanon/resource-origins/v1"
      }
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
      "external": true,
      "overview": [],
      "resourceOrigins": {
        "resources": [
          {
            "node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
            "path": "CONTEXT/references/ne68be75ed7bf392/docs/change-workflow.md",
            "repo_path": "nodes/library/development-workflow/docs/change-workflow.md"
          },
          {
            "node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
            "path": "CONTEXT/references/ne68be75ed7bf392/docs/filesystem-cleanup.md",
            "repo_path": "nodes/library/development-workflow/docs/filesystem-cleanup.md"
          },
          {
            "node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
            "path": "CONTEXT/references/ne68be75ed7bf392/docs/version-provenance-python.md",
            "repo_path": "nodes/library/development-workflow/docs/version-provenance-python.md"
          }
        ],
        "schema": "contextcanon/resource-origins/v1"
      }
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
      "external": true,
      "overview": []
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
      "why": "Repository history should show the reason without reconstructing chat history.",
      "illustrativeAlias": "DW#1"
    },
    {
      "group": "Recoverable planning",
      "id": "CCW-001",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "Before starting a new coherent development block, record a short purpose and checklist in the project's durable planning surface; use `PLAN.md` when the project follows this workflow convention.",
      "title": "Plan a coherent change block before editing",
      "why": "Repository state must explain what work is in progress even if the chat, model session, or tool run disappears.",
      "illustrativeAlias": "DW#2"
    },
    {
      "group": "Recoverable planning",
      "id": "CCW-002",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "When a listed step is actually complete, mark its `PLAN.md` checkbox `[x]` immediately rather than reconstructing completion at the end of a long session.",
      "title": "Checkpoint completed plan items immediately",
      "why": "Immediate checkpoints turn PLAN into a reliable recovery ledger instead of requiring plan archaeology after an interruption.",
      "illustrativeAlias": "DW#3"
    },
    {
      "group": "Recoverable planning",
      "id": "CCW-003",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "Put decisions, active constraints, accepted state, and next steps needed to resume work in repository documentation such as `PLAN.md`, `STATE.md`, or the project's equivalent rather than relying on chat history or model memory.",
      "title": "Keep recovery-critical knowledge in the repository",
      "why": "Long conversations and agent sessions are transient; the repository is the durable shared recovery point for humans and tools.",
      "illustrativeAlias": "DW#4"
    },
    {
      "group": "Recoverable planning",
      "id": "CCW-007",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "When the project owner resumes work after a short conversational interruption, explicitly says to continue, and reports no intervening repository changes, continue from the last established branch/PR state unless a repository operation gives evidence that it changed. Do not spend a new work cycle re-checking already established repository facts merely to prove that nothing happened.",
      "title": "Resume recent explicit continuation without re-proving unchanged state",
      "why": "In a controlled single-owner workflow, repeated defensive re-verification consumes the useful working window without adding evidence. Any stated or observed intervening change still invalidates this assumption.",
      "illustrativeAlias": "DW#5"
    },
    {
      "group": "Transparent machine semantics",
      "id": "CCW-012",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "When Markdown is also parsed, compiled, extracted, or otherwise given machine-significant meaning, every field or wording whose value affects machine semantics must live in an explicitly marked machine structure rather than being inferred from ordinary presentation prose. Keep that machine significance recognizable in rendered and review surfaces; rendering may style or summarize the control structure, but must not make the machine/human boundary indistinguishable.",
      "title": "Mark machine-significant Markdown explicitly",
      "why": "Humans must be able to tell which Markdown is freely editable presentation and which content participates in operational semantics; hidden parser contracts turn harmless-looking prose edits into surprising behavior.",
      "illustrativeAlias": "DW#6"
    },
    {
      "group": "Transparent machine semantics",
      "id": "CCW-015",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "When writing Markdown links to repository-local files or directories, keep the real filesystem path as the semantic source of truth but percent-encode the Markdown link destination as a URI path instead of embedding raw spaces or Markdown/URL-sensitive path characters.",
      "title": "Render repository-local Markdown links URL-safely",
      "why": "Valid repository filenames can contain spaces, `#`, `%`, parentheses and other characters that Markdown consumers parse differently; URL-safe link destinations keep links portable across IDEs, GitHub and other renderers without forcing artificial filename restrictions.",
      "illustrativeAlias": "DW#7"
    },
    {
      "group": "Filesystem robustness",
      "id": "CCW-016",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "For tool-owned disposable directories, use a shared bounded-retry deletion method, tolerate empty leftovers from temporary filesystem locks, and retry later. Never follow links or remove unknown files; fail on missing or corrupt authoritative data. Follow the detailed method in `docs/filesystem-cleanup.md`.",
      "title": "Treat directory cleanup as best-effort, but authoritative data as strict",
      "why": "Windows antivirus/indexers and other concurrent processes can outlive a cleanup attempt. One transient lock must not break a later unrelated build, but cleanup tolerance must never hide lost project data.",
      "illustrativeAlias": "DW#8"
    },
    {
      "group": "Proportional verification",
      "id": "CCW-004",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "For one coherent correction block, make the related authoring/code changes and run proportionate focused checks first; do not repeat the project's most expensive generated-output, integration, packaging, or full verification cycle after every micro-edit.",
      "title": "Batch related edits before expensive final verification",
      "why": "Final verification is valuable, but repeating it on superseded intermediate heads adds ceremony without increasing confidence in the candidate that will actually be reviewed or merged.",
      "illustrativeAlias": "DW#9"
    },
    {
      "group": "Proportional verification",
      "id": "CCW-009",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "When the project owner explicitly approves a coherent implementation scope and says intermediate product review is unnecessary, mark the Fast Track as active in the durable PLAN with its scope and exit condition, keep recovery checkpoints and focused verification inside bounded work blocks, and defer repeated PR-description polish, full CI, generated-output regeneration, and other review ceremony until the coherent review candidate. When the Fast Track ends, record that closure before returning to ordinary review cadence.",
      "title": "Use owner-approved Fast Track blocks without weakening the final gate",
      "why": "Explicit delegation can remove intermediate coordination cost without sacrificing recoverability. Visible start/scope/exit/closure boundaries prevent a long single-worker Fast Track from becoming undocumented process state, while final human review and exact-head merge verification remain unchanged.",
      "illustrativeAlias": "DW#10"
    },
    {
      "group": "Proportional verification",
      "id": "CCW-005",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "A coherent development block may be presented for project-owner review while understood and disclosed CI failures or generated drift remain. After explicit project-owner approval and before merging, require the exact current head to pass the project's complete merge-gate verification, including zero generated drift when generated canonical output is part of the project contract.",
      "title": "Require exact-head green verification at the merge gate, not the first review gate",
      "why": "Human review should happen before spending finalization effort on a candidate that may still change, while the accepted branch remains protected by a strict reproducibility gate.",
      "illustrativeAlias": "DW#11"
    },
    {
      "group": "Proportional verification",
      "id": "CCW-013",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "When actively testing an installable Python tool from a development checkout, prefer one editable install (`uv tool install --editable .`) and pull subsequent revisions with Git rather than reinstalling each version, when the environment supports it.",
      "title": "Prefer editable installs for repeated owner testing",
      "why": "This keeps the owner-test loop short and makes the tested command follow the current checkout.",
      "illustrativeAlias": "DW#12"
    },
    {
      "group": "Proportional verification",
      "id": "CCW-014",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "When an executable tool is tested from a changing Git checkout, keep its release version stable until a real release/version boundary, but make runtime version output identify the current VCS state with the branch/ref when available, commit identity, and dirty state. Treat the commit identity as authoritative and the branch/ref as human orientation; release artifacts without checkout metadata still report the canonical release version.",
      "title": "Expose development provenance without micro-bumping releases",
      "why": "Humans and agents must be able to distinguish different development code behind the same release baseline without turning every branch, documentation edit, or review iteration into release-version ceremony.",
      "illustrativeAlias": "DW#13"
    },
    {
      "group": "Human review gate",
      "id": "CCW-011",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "Applicable Context constrains a task; it does not silently expand its writable scope.",
      "title": "Expand change scope explicitly",
      "why": "A local task must not acquire wider impact merely because broader Context was loaded.",
      "illustrativeAlias": "DW#14"
    },
    {
      "group": "Human review gate",
      "id": "CCW-006",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "Keep a review PR or equivalent change set open until the project owner explicitly approves the reviewed result.",
      "title": "Do not merge without explicit project-owner approval",
      "why": "Green automation proves only the properties it checks; it does not prove that the product, architecture, or documentation is acceptable to its human owner.",
      "illustrativeAlias": "DW#15"
    },
    {
      "group": "Accepted baseline",
      "id": "CCW-008",
      "modifications": [],
      "origin_node_id": "c4c94726-3cc7-4df6-b779-72bbf9c06f40",
      "origin_node_name": "Development Workflow",
      "statement": "After a reviewed change is successfully merged into the accepted branch, reconcile the durable repository state that records the accepted baseline before starting the next coherent development block. Record the merge outcome in `PLAN.md`, update `STATE.md` or equivalent current-state documentation, and refresh README/CHANGELOG or review-status wording made stale by the merge when applicable.",
      "title": "Close the post-merge baseline checkpoint before new development",
      "why": "The merge itself creates project facts after the merge candidate was frozen. Without a post-merge checkpoint, the accepted code can be correct while recovery documentation still describes the pre-merge state.",
      "illustrativeAlias": "DW#16"
    },
    {
      "group": "Development infrastructure",
      "id": "GH-001",
      "modifications": [],
      "origin_node_id": "ccf4d7ee-4db1-4110-9ddc-5d70c69cf2bc",
      "origin_node_name": "GitHub",
      "statement": "Manage workflow Issues, Pull Requests, reviews, checks/CI status, and merge state in the project's GitHub repository. Branches and commits remain ordinary Git objects; when a capable local harness is available, edit and test the local working tree directly rather than treating GitHub file APIs as a substitute filesystem.",
      "title": "Use GitHub development objects",
      "why": "The workflow should use standard GitHub semantics and tools while local code work stays local when possible.",
      "illustrativeAlias": "GH#1"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-B97F676A25A3",
      "modifications": [],
      "origin_node_id": "e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08",
      "origin_node_name": "Llama Dispatcher",
      "statement": "Maintain each configuration fact once in the layer that owns it; do not put engine flags in profiles, model paths in engine files, or duplicate model sampling defaults. Shared instance configuration must not duplicate operating-system-specific runtime paths; launchers should supply machine-local binary and model roots explicitly, with environment variables only as documented optional fallbacks. Backend-specific process environment such as GPU-selection variables belongs in the engine configuration and is applied by Dispatcher when it launches llama.cpp rather than being required in the caller's shell. Instance repositories under `instances/<name>/` are user-owned independent Git repositories: Dispatcher core ignores their contents and must not register or manage them as Git submodules.",
      "title": "Keep configuration in its owning layer",
      "why": "Clear ownership prevents conflicting configuration, repeated maintenance, and hidden ambient startup state.",
      "illustrativeAlias": "LD#1"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-D855038AE157",
      "modifications": [],
      "origin_node_id": "e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08",
      "origin_node_name": "Llama Dispatcher",
      "statement": "Configuration is deep-merged in this order: model defaults, instance engine defaults, profile, ensemble model entry; ad-hoc llama.cpp CLI overrides have highest priority.",
      "title": "Configuration precedence",
      "why": "A deterministic precedence order makes the effective llama.cpp configuration predictable.",
      "illustrativeAlias": "LD#2"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-BEC5C7AA7DF9",
      "modifications": [],
      "origin_node_id": "e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08",
      "origin_node_name": "Llama Dispatcher",
      "statement": "Manage dependencies with uv rather than direct pip, conda, or poetry commands, and run tests or project executions through uv run.",
      "title": "Use uv for project dependency and execution workflows",
      "why": "The project uses one dependency and execution workflow to keep environments consistent.",
      "illustrativeAlias": "LD#3"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-B08B43994998",
      "modifications": [],
      "origin_node_id": "e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08",
      "origin_node_name": "Llama Dispatcher",
      "statement": "Strictly separate observed, declared, and unknown facts.",
      "title": "Separate observed, declared, and unknown facts",
      "why": "Implementation and documentation should not turn assumptions into asserted project facts.",
      "illustrativeAlias": "LD#4"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-1C62845C8746",
      "modifications": [],
      "origin_node_id": "e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08",
      "origin_node_name": "Llama Dispatcher",
      "statement": "Configuration describes intent; code implements it, never the other way around.",
      "title": "Configuration states intent",
      "why": "Runtime transformation should follow explicit configuration instead of hidden code-side policy.",
      "illustrativeAlias": "LD#5"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-55B57FDB7635",
      "modifications": [],
      "origin_node_id": "e3e6391b-6eb7-4b2a-ba1d-f969a65bbf08",
      "origin_node_name": "Llama Dispatcher",
      "statement": "Prefer small, understandable changes.",
      "title": "Prefer small understandable changes",
      "why": "Small coherent changes are easier to review, test, and reason about.",
      "illustrativeAlias": "LD#6"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-CF84E4C6F53C",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Normalize parameter keys by removing leading dashes, replacing underscores with dashes, and mapping known shorthands or aliases to canonical long forms without leading dashes.",
      "title": "Canonicalize parameter names",
      "why": "One canonical representation prevents silent mismatches across defaults, profiles, ensembles, CLI input, and telemetry.",
      "illustrativeAlias": "DC#1"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-984989C18F45",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Add new llama.cpp parameters to PARAM_MAPPING in dispatcher.py when shorthand or spelling canonicalization is required.",
      "title": "Register new llama.cpp parameters",
      "why": "The mapping is the explicit source for translating accepted aliases into canonical parameter names.",
      "illustrativeAlias": "DC#2"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-A289C8E1C079",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "For parameters configured by the selected alias, Dispatcher policy overwrites client values; request parameters not managed by that alias pass through unchanged.",
      "title": "Dispatcher policy overrides managed client values",
      "why": "Central configuration must be authoritative without blocking unrelated OpenAI-compatible or future llama.cpp request fields.",
      "illustrativeAlias": "DC#3"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-011D1E449CE4",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "When chat_template_kwargs is configured for an alias, replace the client object with the configured object rather than recursively merging it.",
      "title": "Replace chat_template_kwargs as one policy value",
      "why": "The runtime treats chat_template_kwargs as one Dispatcher policy value.",
      "illustrativeAlias": "DC#4"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-42B7C96FD895",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Preserve client intent before transformation and log the request resolution and effective values after policy enforcement and optional target remapping.",
      "title": "Preserve and log request transformation",
      "why": "Telemetry must show both what the client requested and what llama.cpp actually received.",
      "illustrativeAlias": "DC#5"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-31FE7C306176",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Exclude messages, prompt, and input from proxy parameter snapshots while retaining request control parameters.",
      "title": "Do not duplicate prompt content in proxy telemetry",
      "why": "Telemetry should capture request controls without duplicating conversation or prompt content.",
      "illustrativeAlias": "DC#6"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-0683CD8DD4E6",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "In ensemble operation, clients must connect to the Dispatcher proxy rather than directly to the internal llama.cpp server.",
      "title": "Clients must use the Dispatcher proxy",
      "why": "Direct llama.cpp access bypasses virtual aliases, Dispatcher parameter injection, alias remapping, and proxy telemetry.",
      "illustrativeAlias": "DC#7"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-E8D9548EEF1A",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Do not modify an execution_runs record after it has been written.",
      "title": "Execution runs are immutable historical headers",
      "why": "execution_runs is the historical run header.",
      "illustrativeAlias": "DC#8"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-A55465DE0A77",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Record exactly one serve_model_instance even in Single Profile Mode.",
      "title": "Record a runtime model instance in every mode",
      "why": "Evaluations remain homogeneous between single-profile and ensemble modes.",
      "illustrativeAlias": "DC#9"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-4C56740CAE0C",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Validate external FastAPI endpoint payloads with Pydantic models or explicit validation.",
      "title": "Validate FastAPI payloads",
      "why": "External request data must be checked before it enters orchestration logic.",
      "illustrativeAlias": "DC#10"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-D8F736F7E29E",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Do not use blocking calls such as time.sleep or subprocess.run in the orchestrator; start subprocesses and consume their logs asynchronously.",
      "title": "Keep orchestration non-blocking",
      "why": "Blocking calls would stall the asynchronous service.",
      "illustrativeAlias": "DC#11"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-7C2D6BDA8E2A",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "metrics_bench.speed_error is mandatory.",
      "title": "Benchmark speed error is mandatory",
      "why": "Benchmark measurements should carry their uncertainty.",
      "illustrativeAlias": "DC#12"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-1E18D00C3698",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "metrics_eval.perplexity_error is mandatory where available.",
      "title": "Perplexity error is mandatory when available",
      "why": "Evaluation measurements should carry their uncertainty when it can be computed.",
      "illustrativeAlias": "DC#13"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-21DD5242E6FD",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Do not record a measurement without an error value when repetitions are available.",
      "title": "Repeated measurements require an error value",
      "why": "Repeated measurements provide the information needed to report uncertainty.",
      "illustrativeAlias": "DC#14"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-F1D506B24D9F",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Make new features testable first with --compile-only or /debug/preview where applicable.",
      "title": "Make new behavior previewable before full operation",
      "why": "Configuration and request transformations should be inspectable before a full runtime path is exercised.",
      "illustrativeAlias": "DC#15"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-67CE0D860DA2",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "For schema evolution, avoid destructive updates to existing measurement data, use PRAGMA user_version, and map migrations in a controlled manner in database_manager.py.",
      "title": "Future schema evolution safeguards",
      "why": "Measurement history must remain trustworthy across future schema changes.",
      "illustrativeAlias": "DC#16"
    },
    {
      "group": "Onboarding placement",
      "id": "ONB-1BE2684D2D39",
      "modifications": [],
      "origin_node_id": "5a5bf4f7-2cdd-4c35-90bb-4195d9759e5a",
      "origin_node_name": "Dispatcher Code",
      "statement": "Store parameter names in canonical dashed form in the database, but write OpenAI-compatible request JSON keys with underscores when forwarding to llama.cpp.",
      "title": "Store canonical DB keys and OpenAI JSON keys",
      "why": "Internal canonicalization and the external OpenAI-compatible API use different naming conventions.",
      "illustrativeAlias": "DC#17"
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
      "sha": "9c3f60c329c32126ef07d3d0714dbaf18d8087283c59eb038f31ce9cd1d5d09f",
      "text": "# Llama Dispatcher\n\nAn asynchronous orchestrator and OpenAI-compatible proxy for `llama.cpp`. It compiles configured profiles and ensembles, runs llama.cpp, and exposes centrally managed client aliases through the Dispatcher proxy.\n\n> **Important:** Clients connect to the Dispatcher proxy, not directly to llama.cpp. Exact defaults and the canonical proxy/port rules are maintained in [Project Context](CONTEXT.md).\n\n---\n\n## Table of Contents\n\n1. [Core Idea and Separation of Concerns](#1-core-idea-and-separation-of-concerns)\n2. [Directory Structure](#2-directory-structure)\n3. [Instance Concept and Git Separation](#3-instance-concept-and-git-separation)\n4. [Configuration Cascade](#4-configuration-cascade)\n5. [Profile Structure](#5-profile-structure)\n6. [Engine Templates and Instance Engines](#6-engine-templates-and-instance-engines)\n7. [Ensemble Structure](#7-ensemble-structure)\n8. [The Proxy – Model Aliases and Parameter Injection](#8-the-proxy--model-aliases-and-parameter-injection)\n9. [⚠️ Port Overview – Do Not Mix Up These Two Ports!](#9-️-port-overview--do-not-mix-up-these-two-ports)\n10. [Debug Endpoints](#10-debug-endpoints)\n11. [Serve Modes](#11-serve-modes)\n12. [Bench and Eval](#12-bench-and-eval)\n13. [Database](#13-database)\n14. [CLI Reference](#14-cli-reference)\n15. [Parameter Naming System](#15-parameter-naming-system)\n16. [Starting – Quick Reference](#16-starting--quick-reference)\n\n---\n\n## 1. Core Idea and Separation of Concerns\n\nThe project separates shared model defaults, machine-specific instance configuration, Dispatcher code, and local instance data. Change the layer that owns the concern; the canonical ownership rules are maintained in [Project Context](CONTEXT.md).\n---\n\n## 2. Directory Structure\n\n```\nLlama_Dispatcher/\n├── src/\n│   └── dispatcher.py          # Orchestrator + Proxy + API\n├── defaults/\n│   ├── gemma.yaml             # Gemma Sampling Defaults (serve section)\n│   ├── llama.yaml             # Llama Sampling Defaults\n│   ├── qwen.yaml              # Qwen Sampling Defaults\n│   └── engine-templates/      # Templates to copy to instances/<name>/engines/\n│       ├── cuda.yaml\n│       ├── vulkan.yaml\n│       └── sycl.yaml\n├── instances/                 # user-owned Git repos, ignored by Dispatcher core\n│   ├── Laptop/\n│   │   ├── instance.yaml      # machine_guid, nickname\n│   │   ├── engines/\n│   │   │   └── vulkan.yaml    # GPU/backend policy; optional standalone bin_dir fallback\n│   │   ├── ensembles/\n│   │   │   └── thinkpad.yaml\n│   │   ├── profiles/\n│   │   │   └── Thinkpad_vulkan_gemma_26B_A4B.yaml\n│   │   └── data/\n│   │       └── metrics.db     # SQLite (not versioned)\n│   └── Speedy/\n│       ├── instance.yaml\n│       ├── engines/\n│       │   └── cuda.yaml\n│       ├── ensembles/\n│       │   └── 3090.yaml\n│       ├── profiles/\n│       └── data/\n└── pyproject.toml\n```\n\n---\n\n## 3. Instance Concept and Git Separation\n\nEach runtime environment has its own instance under `instances/<name>/`. These directories are **independent, user-owned Git repositories**. The Dispatcher repository ignores their contents and does not register or manage them as Git submodules.\n\nThat boundary is intentional:\n\n- Dispatcher core owns code, defaults and generic documentation.\n- An instance repository owns its identity (`machine_guid`), profiles, engines and ensembles.\n- Windows and WSL should use separate instance identities when their measurements must remain distinguishable, for example `Laptop_Win` and `Laptop_WSL`.\n- Machine-local binary and model roots are supplied at process start rather than hard-coded into profiles.\n\n### Fresh Install / Attach an Instance\n\nClone the instance directly into the desired `instances/<name>` directory:\n\n```bash\ngit clone https://github.com/SomeSunlight/Llama_Dispatcher.git\ncd Llama_Dispatcher\n\ngit clone https://github.com/SomeSunlight/Llama_Dispatcher_Laptop_WSL.git instances/Laptop_WSL\nuv sync\n```\n\nNo `git submodule` commands are required. Normal Git commands inside the instance repository are sufficient.\n\nPortable profiles use `${LLAMA_MODEL_ROOT}` for the common model directory:\n\n```yaml\ncommon:\n  m: \"${LLAMA_MODEL_ROOT}/gemma-4-26B.gguf\"\n```\n\nThe concrete runtime paths are supplied explicitly:\n\n```bash\nuv run src/dispatcher.py serve --ensemble thinkpad-sycl --instance Laptop_WSL \\\n  --bin-dir /path/to/llama.cpp/build/bin \\\n  --model-root /mnt/c/AI_Models/LLM/GGUF_Raw\n```\n\n`--bin-dir` and `--model-root` are process-local overrides and do not rewrite the instance repository. `--model-root` has precedence over the optional `LLAMA_MODEL_ROOT` environment fallback.\n\n`instance.yaml` carries the runtime identity used by metrics. Do not reuse the same `machine_guid` for distinct Windows and WSL instances if their measurements need to remain distinguishable.\n\n### Daily Workflow after Configuration Changes\n\nWork inside the instance like any ordinary Git repository:\n\n```bash\ncd instances/Laptop_WSL\ngit status\ngit add .\ngit commit -m \"Update Laptop WSL configuration\"\ngit push\n```\n\n### What `--instance` does\n\nWhen using the instance layout, pass `--instance`; omitting it selects the legacy root-level lookup mode. A missing requested instance is currently created automatically. Canonical behavior and current state are maintained in [Project Context](CONTEXT.md).\n\n---\n\n## 4. Configuration Cascade\n\nConfiguration is layered from model defaults through the instance engine and profile to the ensemble entry; later layers override earlier ones. Profiles explicitly reference their model and engine defaults, and ad-hoc CLI overrides sit above the cascade. Machine-local launch paths supplied by `--bin-dir` and `--model-root` are process-level runtime inputs and do not become persisted profile configuration. The canonical ownership and precedence rules are maintained in [Project Context](CONTEXT.md).\n---\n\n## 5. Profile Structure\n\nProfiles describe a model on specific hardware. They have three operational mode sections (`serve`, `bench`, `eval`) and one common section (`common`). Portable profiles may use `${LLAMA_MODEL_ROOT}` rather than embedding an operating-system-specific absolute model directory.\n\n```yaml\n# instances/Laptop/profiles/Thinkpad_vulkan_gemma_26B_A4B.yaml\nname: \"Thinkpad_vulkan_gemma_26B_A4B\"\ndescription: \"Gemma 4 26B QAT, Vulkan build, reduced context\"\n\ndefaults:\n  model: \"gemma\"    # → defaults/gemma.yaml  (Sampling Defaults)\n  engine: \"vulkan\"  # → instances/Laptop/engines/vulkan.yaml  (GPU/backend policy)\n\ncommon:\n  m: \"${LLAMA_MODEL_ROOT}/gemma-4-26B.gguf\"\n  c: 16384\n  threads: 1\n  cache-type-k: \"q4_0\"\n  cache-type-v: \"q4_0\"\n\nserve:\n  ubatch-size: 2048\n  batch-size: 2048\n  parallel: 1\n  cont-batching: true\n  jinja: true       # Required for Gemma 4\n  port: 8081        # Fallback if not defined in Ensemble\n  host: \"0.0.0.0\"\n  ctx-checkpoints: 0\n  # no-kv-offload and cache-ram come from engines/vulkan.yaml\n\nbench:\n  r: 1\n  pg:\n    - [512, 128]\n    - [16384, 128]\n    - [\"MAX_CONTEXT\", 128]\n\neval:\n  c: 8192\n  b: 512\n  ot: null   # removes the override-tensor flag for Perplexity\n```\n\n**Shorthands** are canonized: `m` → `model`, `c` → `ctx-size`, `ngl` → `n-gpu-layers`, `ctk` → `cache-type-k`, `ot` → `override-tensor`.\n\n---\n\n## 6. Engine Templates and Instance Engines\n\nEngine files separate what is binary/hardware-specific from the model. They are embedded into the `common:` and `serve:` sections of the profile via **deep merge**. A standalone instance may keep a `bin_dir` fallback in its engine file, but launchers that manage llama.cpp builds should pass `--bin-dir` explicitly so the same instance can run unchanged on multiple operating systems.\n\n**Template** (Template under `defaults/engine-templates/`):\n```yaml\n# defaults/engine-templates/vulkan.yaml  – ONLY a template, not used directly\nbin_dir: \"c:\\\\llama-cpp\\\\server\\\\server_vulkan\"\n```\n\n**Instance-specific Engine** (Adjust after copying the template):\n```yaml\n# instances/Laptop/engines/vulkan.yaml\nbin_dir: \"c:\\\\llama.cpp\\\\server\\\\server_06_vulcan\"\n\ncommon:\n  n-gpu-layers: 99   # all layers on GPU\n  split-mode: none   # no Multi-GPU\n  main-gpu: 0\n  flash-attn: on\n\nserve:\n  no-kv-offload: true  # Vulkan does not support KV-offloading\n  cache-ram: 0         # prevents Vulkan-specific crashes\n```\n\nSearch order: `instances/<name>/engines/` → `defaults/engine-templates/` (fallback). An explicit `--bin-dir` overrides the resulting binary directory only for the current process.\n\n---\n\n## 7. Ensemble Structure\n\nEnsembles define which models are offered together in the llama.cpp router, and which model aliases the **Proxy** makes visible to the outside.\n\n```yaml\n# instances/Laptop/ensembles/thinkpad.yaml\n\ndefaults:\n  engine: \"vulkan\"   # → instances/Laptop/engines/vulkan.yaml  (for bin_dir)\n\ndispatcher:\n  port: 8001         # Dispatcher-Proxy port (clients point here)\n\nengine:\n  port: 8081         # llama.cpp-server port (internal, Dispatcher forwards there)\n  host: \"0.0.0.0\"\n  models_max: 1\n\nmodels:\n  # Real llama.cpp model (occupies VRAM)\n  - profile: \"Thinkpad_vulkan_gemma_26B_A4B\"\n    alias: \"Sparringpartner\"\n    load-on-startup: true\n    chat_template_kwargs:\n      enable_thinking: true\n\n  # Proxy-only Alias: no VRAM, forwards to \"Sparringpartner\"\n  - profile: \"Thinkpad_vulkan_gemma_26B_A4B\"\n    alias: \"agent\"\n    target: \"Sparringpartner\"\n    chat_template_kwargs:\n      enable_thinking: false\n    sampling:\n      temperature: 0.3\n      top_k: 20\n      top_p: 0.9\n      min_p: 0.1\n      repeat_penalty: 1.1\n```\n\n**Key Concepts:**\n\n| Field | Meaning |\n|---|---|\n| `defaults.engine` | Reads `bin_dir` from the instance engine file unless `--bin-dir` overrides it for this process |\n| `dispatcher.port` | Port of the Dispatcher-Proxy (clients) |\n| `engine.port` | Port of llama.cpp (internal) |\n| `target: \"alias\"` | Proxy-only: no INI entry, rewritten to target alias |\n| `chat_template_kwargs` | Injected by the Proxy into every request (e.g., `enable_thinking`) |\n| `sampling:` | Sampling parameters that the Proxy injects and overrides |\n\n---\n\n## 8. The Proxy – Model Aliases, Parameter Resolution, and Logging\n\nThe Dispatcher is the client-facing OpenAI-compatible proxy. It resolves each public alias to its backing profile and optional target model, enforces configured policy, and forwards unmanaged request fields unchanged. It distinguishes client parameters, compiled Dispatcher policy parameters, and the effective parameters sent to llama.cpp.\n\nThe canonical request-state vocabulary, precedence rules, and current provenance limitation are maintained in [Project Context](CONTEXT.md). The flow below remains the operational illustration.\n\n### Configuration and request flow\n\n```text\n                         CONFIGURATION SOURCES\n\n  defaults/<model>.yaml     instance engine      profile YAML      ensemble entry\n  (model defaults)          (engine defaults)    (model/mode)      (alias overrides)\n          \\                      |                    |                  /\n           \\_____________________|____________________|_________________/\n                                  |\n                                  v\n                    Dispatcher compiles alias policy\n                    - public alias -> resolved profile\n                    - public alias -> sampling policy\n                    - optional public alias -> target alias\n                                  |\n                                  |\nCLIENTS                           |                         llama.cpp\nOpen WebUI / Goose / curl         |                         internal server\n                                  |\nPOST /v1/chat/completions         |\n{                                 |\n  \"model\": \"agent\",             |\n  \"temperature\": 0.9,            |\n  \"max_tokens\": 4096             |\n} ------------------------------> Dispatcher\n                                  | 1. preserve client snapshot\n                                  | 2. resolve profile for \"agent\"\n                                  | 3. overwrite configured values\n                                  |    temperature: 0.9 -> 0.3\n                                  | 4. pass through unmanaged values\n                                  |    max_tokens: 4096\n                                  | 5. remap model when target is set\n                                  |    agent -> Sparringpartner\n                                  | 6. preserve effective snapshot + diff\n                                  v\n                         POST /v1/chat/completions\n                         {\n                           \"model\": \"Sparringpartner\",\n                           \"temperature\": 0.3,\n                           \"max_tokens\": 4096\n                         } ---------------------------> llama.cpp\n```\n\n### Resolution rules\n\nRequest handling preserves client intent, resolves the alias/profile, applies configured policy, passes unmanaged fields through, performs optional target remapping, forwards the effective request, and logs the transformation. `chat_template_kwargs` is enforced as one whole policy object rather than recursively merged. Canonical semantics are maintained in [Project Context](CONTEXT.md).\n### What clients see\n\n```text\nGET http://localhost:8001/v1/models\n-> [\"Sparringpartner\", \"agent\"]   # both visible, one model in VRAM\n```\n\n### Proxy request logging\n\n`metrics_proxy_requests` keeps compatibility with the older schema while adding an\nexplicit v7 model. Historical `req_*` fields were already populated **after**\nDispatcher transformation; despite their names, they contain effective values. They\nremain available for existing queries. New code also writes clearly named fields:\n\n| Field group | Purpose |\n|---|---|\n| `client_model`, `resolved_profile`, `target_model`, `alias_remapped` | Request routing at a glance |\n| `effective_*` | Frequently queried values that actually reached llama.cpp |\n| `client_params_json` | Complete client control parameters before transformation |\n| `effective_params_json` | Complete control parameters forwarded to llama.cpp |\n| `parameter_changes_json` | Changed values with `client`, `effective`, and `source` |\n\nThe JSON snapshots exclude `messages`, `prompt`, and `input`. They record request\ncontrol parameters without duplicating conversation or prompt content in telemetry.\nUnknown or future parameters remain visible in JSON without requiring a schema change.\n\nExample transformation record:\n\n```json\n{\n  \"model\": {\n    \"client\": \"agent\",\n    \"effective\": \"Sparringpartner\",\n    \"source\": \"alias_target\"\n  },\n  \"temperature\": {\n    \"client\": 0.9,\n    \"effective\": 0.3,\n    \"source\": \"dispatcher_policy\",\n    \"configured_for\": \"agent\",\n    \"resolved_profile\": \"3090_gemma_fast_top_quality_workhorse_2x131k_q8\"\n  }\n}\n```\n\nFor the normal operational overview:\n\n```sql\nSELECT *\nFROM v_proxy_request_summary\nORDER BY timestamp DESC;\n```\n\nExisting databases are upgraded additively. Historical effective values are copied\nfrom the legacy fields where their meaning is certain. Historical client aliases,\nclient snapshots, and exact parameter provenance remain `NULL` because they were not\nrecorded and must not be invented.\n\n### Why this design makes sense\n\n- **Consistency**: all clients use the same centrally managed policy.\n- **VRAM efficiency**: multiple public aliases can share one loaded target model.\n- **Transparent telemetry**: SQL shows what the client selected and what actually ran.\n- **Forward compatibility**: arbitrary parameters remain available in JSON snapshots.\n\n---\n\n## 9. ⚠️ Port Overview – Do Not Mix Up These Two Ports!\n\n| Endpoint | Use |\n|---|---|\n| Dispatcher proxy | Client-facing API; aliases and Dispatcher policy are active |\n| llama.cpp server | Internal inference endpoint used by the Dispatcher |\n\nPoint clients at the configured Dispatcher proxy endpoint. Direct llama.cpp access can appear to work while silently bypassing Dispatcher features. The proxy itself has no browser UI.\n\nFor a first check, query `/v1/models` on the configured proxy endpoint: it should show all configured aliases. Use a simple API client such as curl or a minimal Python script before debugging through a full UI; Open WebUI is better treated as a later integration check. Connect directly to llama.cpp only when bypassing Dispatcher features is intentional. Exact default ports and current runtime limitations are maintained in [Project Context](CONTEXT.md).\n\n---\n\n## 10. Debug Endpoints\n\nWhile the Dispatcher is running, two debug endpoints are available:\n\n### `GET /debug/config`\n\nShows the current proxy configuration:\n\n```bash\ncurl http://localhost:8001/debug/config\n```\n\nResponse:\n```json\n{\n  \"status\": \"running\",\n  \"llama_port\": 8081,\n  \"aliases\": [\n    {\n      \"alias\": \"Sparringpartner\",\n      \"type\": \"real\",\n      \"target\": null,\n      \"injected_params\": {\"temperature\": 1.0, \"chat_template_kwargs\": {\"enable_thinking\": true}}\n    },\n    {\n      \"alias\": \"agent\",\n      \"type\": \"proxy-only\",\n      \"target\": \"Sparringpartner\",\n      \"injected_params\": {\"temperature\": 0.3, \"chat_template_kwargs\": {\"enable_thinking\": false}}\n    }\n  ]\n}\n```\n\n### `POST /debug/preview`\n\nSimulates the proxy transformation **without forwarding** – ideal for testing before an actual start:\n\n```bash\ncurl http://localhost:8001/debug/preview \\\n  -H \"Content-Type: application/json\" \\\n  -d '{\"model\":\"agent\",\"messages\":[{\"role\":\"user\",\"content\":\"Hello\"}],\"temperature\":0.9}'\n```\n\nResponse shows:\n- `original_model` vs. `forwarded_model`\n- `injected_params`: what was injected and what the client sent\n- `overridden_by_client`: what the client wanted but was overwritten\n- `forwarded_body`: the full body that would go to llama.cpp\n\n### Compile-only (without starting the server)\n\n```bash\nuv run src/dispatcher.py serve --ensemble thinkpad --instance Laptop --compile-only\n```\n\nShows the generated INI and the llama.cpp start command, but starts nothing.\n\n---\n\n## 11. Serve Modes\n\n### Ensemble Mode (Standard for operation)\n\n```bash\nuv run src/dispatcher.py serve --ensemble thinkpad --instance Laptop\n```\n\nWorkflow:\n1. Reads `instances/Laptop/ensembles/thinkpad.yaml`\n2. Loads profiles, merges Engine Defaults and Model Defaults (Cascade)\n3. Writes `instances/Laptop/data/thinkpad_models.ini`\n4. Starts llama.cpp: `llama-server --models-preset thinkpad_models.ini ...`\n5. Starts Dispatcher-Proxy on Port 8001\n\nThe Dispatcher port is read from `ensemble.dispatcher.port`; `--api-port` on the CLI overrides it.\n\n### Single Profile Mode (for testing and fine-tuning)\n\n```bash\nuv run src/dispatcher.py serve --profile Thinkpad_vulkan_gemma_26B_A4B --instance Laptop\n```\n\nStarts llama.cpp directly from the profile, without the router-INI. No proxy aliasing.\n\n---\n\n## 12. Bench and Eval\n\n```bash\nuv run src/dispatcher.py bench --profile Thinkpad_vulkan_gemma_26B_A4B --instance Laptop\nuv run src/dispatcher.py eval  --profile Thinkpad_vulkan_gemma_26B_A4B --instance Laptop \\\n    --dataset data/wikitext-2-raw.txt\n```\n\n`MAX_CONTEXT` in `bench.pg` is calculated at runtime as `ctx-size - tg`.\n\n---\n\n## 13. Database\n\nPer instance: `instances/<name>/data/metrics.db` (not versioned).\n\n### Tables\n\n| Table | Content |\n|---|---|\n| `execution_runs` | Immutable run header with effective llama.cpp binary/version, actual main-process CLI/startup parameters, Ensemble/Profile and INI hash |\n| `serve_model_instances` | One instance per loaded model (declared + effective parameters) |\n| `metrics_serve` | One entry per completed request (Tokens, Speed, TTFT, Sampling-Params) |\n| `metrics_lifecycle` | Load/Evict/Unload events |\n| `metrics_bench` | Benchmark results with error bars |\n| `metrics_eval` | Perplexity results |\n| `proxy_requests` | Proxy log: Endpoint, model, injected params, tokens, latency, TTFT |\n\n### Effective runtime provenance\n\n`execution_runs.llama_binary` records the concrete llama.cpp executable actually launched, and\n`execution_runs.llama_version` is queried from that same executable with `--version`.\n`startup_params` contains the effective main-process arguments, not the merged Engine\nconfiguration. An Engine `bin_dir` that was overridden by Dispatcher `--bin-dir` therefore\ndoes not appear as if it produced the measurement. The full effective command remains available\nin `cli_command`.\n\n### Timestamps\n\nAll timestamps are timezone-aware: `YYYY-MM-DD HH:MM:SS+HH:MM` (local time with UTC offset). Sortable, directly readable in DB viewers.\n\n### Views\n\n- `v_serve_telemetry` – Request timings with runtime context plus effective llama.cpp binary/version\n- `v_serve_model_instances` – Loaded model instances with effective args plus run-level llama.cpp provenance\n- `v_router_performance` – Aggregated lifecycle events\n- `v_bench_results` / `v_eval_results` – Measurement results\n\n---\n\n## 14. CLI Reference\n\n### Usage Syntax\n\n```bash\nuv run src/dispatcher.py <mode> [options] [llama.cpp-overrides...]\n```\n\n### Modes (Required argument)\n\n| Mode | Description |\n|---|---|\n| `serve` | Starts llama.cpp + Dispatcher-Proxy. Requires `--ensemble` **or** `--profile` |\n| `bench` | Benchmark (pp/tg speed). Requires `--profile` |\n| `eval` | Perplexity measurement. Requires `--profile` and `--dataset` |\n\n### Options\n\n| Option | Default | Description |\n|---|---|---|\n| `--ensemble NAME` | – | Name of the ensemble YAML (without `.yaml`). For `serve` in router mode with proxy |\n| `--profile NAME` | – | Name of the profile YAML (without `.yaml`). For `serve` single model, `bench`, `eval` |\n| `--instance NAME` | – | Instance name (folder under `instances/`). **Without this parameter, the Dispatcher runs in Legacy Mode** and searches for profiles/ensembles in the project root. No prompt. |\n| `--api-port PORT` | from Ensemble or `8001` | Port of the Dispatcher-Proxy. Overrides `dispatcher.port` in the ensemble YAML |\n| `--dataset PATH` | `data/wikitext-2-raw.txt` | Text file for `eval` (Perplexity) |\n| `--compile-only` | – | Compiles INI and shows the llama.cpp start command, but starts nothing |\n| `--bin-dir PATH` | optional Engine/profile fallback | Process-local llama.cpp binary directory. Prefer this launcher/runtime-manager value; it overrides any persisted fallback and the effective binary/version are recorded in execution telemetry |\n| `--model-root PATH` | `LLAMA_MODEL_ROOT` environment fallback | Expands `${LLAMA_MODEL_ROOT}` in portable YAML paths. CLI takes precedence over the optional environment fallback |\n\n### Ad-hoc llama.cpp Overrides\n\n**All** llama.cpp parameters can be passed directly via the CLI – they overwrite the profile/ensemble with the highest priority. The Dispatcher automatically recognizes and canonizes all spellings (short, long, dash or underscore):\n\n```bash\n# Limit context to 8192 (for quick tests)\nuv run src/dispatcher.py serve --ensemble thinkpad --instance Laptop --ctx-size 8192\n\n# Overwrite parallelism and threads\nuv run src/dispatcher.py bench --profile Thinkpad_vulkan_gemma_26B_A4B --instance Laptop \\\n    --parallel 2 --threads 8\n\n# Overwrite sampling for this start\nuv run src/dispatcher.py serve --ensemble thinkpad --instance Laptop \\\n    --temperature 0.5 --top-k 40\n```\n\nBoolean flags are accepted as `true`/`false` or as a bare flag:\n```bash\n--flash-attn true   # explicit\n--flash-attn        # equivalent (flag without value = true)\n--no-kv-offload     # negating prefix for switches\n```\n\n---\n\n## 15. Parameter Naming System\n\n### The Problem\n\nYAML does not forbid underscores in keys, but llama.cpp uses dashes (`--ctx-size`, `--cache-type-k`). On top of that, there are short and long forms (`-c` vs. `--ctx-size`). The ensemble/profile can come from three sources (Defaults, Engine, Profile), each of which might use different conventions. Without clear rules, typos are silent and ineffective.\n\n### The Solution: Canonicalization\n\nThe Dispatcher normalizes parameter keys to one canonical form before use. Use dashed llama.cpp-style keys in YAML; alternate spellings remain accepted and normalized. Canonical naming rules are maintained in [Project Context](CONTEXT.md).\n\n```yaml\n# ✅ Preferred\ncache-type-k: \"q8_0\"\nflash-attn: true\n\n# ✅ Works (will be canonized to the above)\ncache_type_k: \"q8_0\"\nflash_attn: true\n\n# ✅ Shorthand in common:/serve: works\nngl: 99    # → n-gpu-layers\nc: 65536   # → ctx-size\n```\n\n### Group Keys (YAML only, not to llama.cpp)\n\nThese keys do not exist in llama.cpp – they are YAML comfort wrappers. Their content is flattened before canonicalization:\n\n```yaml\n# The content is packed directly into the parameter list\nsampling:\n  temperature: 1.0\n  top-k: 64\n  top-p: 0.95\n\n# Equivalent to:\ntemperature: 1.0\ntop-k: 64\ntop-p: 0.95\n```\n\nValid group keys: `sampling`, `sampler`, `generation`, `defaults`\n\n### Full Shorthand Table (PARAM_MAPPING)\n\n| Shorthand / Alias | Canonical Long Form |\n|---|---|\n| `c`, `ctx`, `context` | `ctx-size` |\n| `b` | `batch-size` |\n| `ub` | `ubatch-size` |\n| `t` | `threads` |\n| `ngl` | `n-gpu-layers` |\n| `fa` | `flash-attn` |\n| `ctk` | `cache-type-k` |\n| `ctv` | `cache-type-v` |\n| `ot`, `override_tensor`, `override-tensors` | `override-tensor` |\n| `m` | `model` |\n| `temp` | `temperature` |\n| `top_k` | `top-k` |\n| `top_p` | `top-p` |\n| `min_p` | `min-p` |\n| `repeat_penalty` | `repeat-penalty` |\n| `repeat_last_n` | `repeat-last-n` |\n| `presence_penalty` | `presence-penalty` |\n| `frequency_penalty` | `frequency-penalty` |\n| `typical_p`, `typ_p` | `typical-p` |\n| `dynatemp_range` | `dynatemp-range` |\n| `dynatemp_exp`, `dynatemp_exponent` | `dynatemp-exp` |\n| `mirostat_lr` | `mirostat-lr` |\n| `mirostat_ent` | `mirostat-ent` |\n| `dry_multiplier` | `dry-multiplier` |\n| `dry_base` | `dry-base` |\n| `dry_allowed_length` | `dry-allowed-length` |\n| `dry_penalty_last_n` | `dry-penalty-last-n` |\n| `dry_sequence_breaker` | `dry-sequence-breaker` |\n| `sampler_seq` | `sampler-seq` |\n| `sampling_seq` | `sampling-seq` |\n| `hf_repo` | `hf-repo` |\n| `hf_file` | `hf-file` |\n| `model_url` | `model-url` |\n| `model_draft` | `model-draft` |\n| `chat_template` | `chat-template` |\n| `load_on_startup` | `load-on-startup` |\n| `api_key` | `api-key` |\n\n> All other keys: `_` → `-` is sufficient. `cache_type_k` → `cache-type-k` automatically.\n\n### What happens to incoming request parameters (Proxy)\n\nIf a client sends `temperature: 0.9` and the ensemble has `temperature: 0.3` configured,\n**the Proxy always overwrites the client value**. This is intended.\n\nThe sampling parameters managed (and potentially overwritten) by the Proxy are:\n\n`temperature`, `top-p`, `top-k`, `min-p`, `repeat-penalty`, `presence-penalty`,\n`frequency-penalty`, `typical-p`, `dynatemp-range`, `dynatemp-exp`, `mirostat-lr`,\n`mirostat-ent`, `dry-multiplier`, `dry-base`, `dry-allowed-length`, `dry-penalty-last-n`,\n`sampler-seq`, `repeat-last-n`\n\n**In the database**, they are stored in canonical form (dashes).\n**In the JSON body** sent to llama.cpp, they are written with underscores (`top_k`, `temperature`) – this is what the OpenAI-compatible llama.cpp API expects.\n\n`chat_template_kwargs` is a special case: it is injected as a Proxy parameter,\nbut does not appear in the llama.cpp-INI.\n\n---\n\n## 16. Starting – Quick Reference\n\n```bash\n# Start Ensemble (Proxy + llama.cpp)\nuv run src/dispatcher.py serve --ensemble thinkpad --instance Laptop\nuv run src/dispatcher.py serve --ensemble 3090    --instance Speedy\n\n# Portable Windows/WSL start when runtime paths differ\nuv run src/dispatcher.py serve --ensemble thinkpad --instance Laptop \\\n  --bin-dir /path/to/llama.cpp/build/bin \\\n  --model-root /path/to/shared/models\n\n# Compile only, do not start\nuv run src/dispatcher.py serve --ensemble thinkpad --instance Laptop --compile-only\n\n# Check proxy configuration (during operation)\ncurl http://localhost:8001/debug/config\n\n# Simulate request transformation (during operation)\ncurl http://localhost:8001/debug/preview \\\n  -H \"Content-Type: application/json\" \\\n  -d '{\"model\":\"agent\",\"messages\":[{\"role\":\"user\",\"content\":\"test\"}], \"temperature\":0.9}'\n\n# See models (like Open WebUI)\ncurl http://localhost:8001/v1/models\n\n# Backup instance (Laptop)\ncd instances/Laptop_WSL && git add . && git commit -m \"Update\" && git push\n\n# Fresh Install on a new machine (all 3 repos in one go)\ngit clone https://github.com/SomeSunlight/Llama_Dispatcher.git\ncd Llama_Dispatcher\ngit clone https://github.com/SomeSunlight/Llama_Dispatcher_Laptop_WSL.git instances/Laptop_WSL\ngit clone https://github.com/SomeSunlight/Llama_Dispatcher_Speedy_Win.git instances/Speedy_Win\nuv sync\n```"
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
      "sha": "21ac62e2449effee4c2172ba02438c2f5093c9dc7e0235684fcb78801b851060",
      "text": "# Executing a Development Block\n\nUse this when a coherent project change is being designed, implemented, resumed after interruption, prepared for project-owner review, finalized for merge, or closed after merge.\n\nThe aim is **recoverability without ceremony for ceremony's sake**: the repository should always say what is being done and what is already complete, while expensive or repetitive verification is performed at the points where it adds confidence.\n\n## 1. Put the block in PLAN before editing\n\nBefore changing implementation, context structure, or substantial documentation:\n\n1. ensure an Issue records why the change exists;\n2. add a short subsection to `PLAN.md` (or the equivalent) and reference the Issue;\n3. list concrete checkboxes that are small enough to show meaningful progress.\n\nThe planned scope is the writable scope. Reading inherited or shared Context does not add it; expand the plan explicitly before editing broader areas.\n\nDo not make the checklist a transcript of every command. It is a recovery map for the development intent.\n\n## 2. Check off completed work immediately\n\nWhen one listed step is actually complete, change its checkbox to `[x]` immediately.\n\nA completed step should not remain unchecked merely because the whole block is unfinished. Conversely, do not check a step merely because editing started; include the verification that makes that step genuinely complete.\n\nThis gives a new human or LLM session a simple recovery procedure:\n\n```text\nread the project entry context / README\n→ read STATE.md or equivalent when current position matters\n→ read the active PLAN.md block\n→ continue at the first unchecked item\n```\n\nChat history may add useful discussion, but it must not be required to reconstruct the active plan.\n\n### Resuming after a short conversational interruption\n\nIn a controlled single-owner workflow, a short interruption in the chat does not by itself make repository state suspect.\n\nWhen the project owner returns after a short pause, explicitly says to continue, and does not report any intervening repository change, resume from the last established branch/PR state. Do not spend the next work window re-fetching the whole repository, PR, and CI history merely to prove that nothing changed.\n\nRe-check exact mutable state when there is a concrete reason: the project owner reports another edit, the repository rejects a write because the head moved, a tool result contradicts the last checkpoint, or the next operation itself requires an exact current identity.\n\n## 3. Work in coherent edits, not micro-cycles\n\nThe project's most expensive full verification cycle should not run after every tiny wording or implementation edit when the result will immediately be superseded.\n\nFor one coherent correction block, the normal flow is:\n\n```text\nPLAN checkpoint\n      ↓\nrelated authoring / implementation edits\n      ↓\nfocused tests / repository checks\n      ↓\nCI may expose known generated drift or another understood intermediate failure\n      ↓\npresent one coherent review candidate\n      ↓\nproject-owner review\n      ↓\nif corrections are requested → return to coherent edits\n      ↓\nif project owner approves the large line\n      ↓\nfinal generated-output / packaging / release cleanup as applicable\n      ↓\nexact-head complete merge-gate verification\n      ↓\nmerge to the accepted branch\n      ↓\npost-merge accepted-baseline/state checkpoint\n      ↓\nnext coherent development block\n```\n\nIf a change introduces new deterministic behavior, test that behavior before relying on broader integration or generated-output checks. If several related edits all change the same generated material, allow them to settle before regenerating that material.\n\nThe important distinction is that **review-ready and merge-ready are different states**. A successful merge is followed by one small closure step because the merge itself creates facts that a pre-merge candidate cannot truthfully record.\n\n### Owner-approved Fast Track blocks\n\nSometimes the project owner has already reviewed the product direction and explicitly delegates a coherent implementation phase without wanting to approve every intermediate block. In that case, keep the recovery map and meaningful focused checks, but do not manufacture repeated PR handoffs, full CI cycles, generated-output refreshes, or status-polish commits merely because normal review would have happened between those blocks.\n\nFast Track changes **cadence, not authority**: the work still stays on a review branch, PLAN remains current enough to resume after interruption, unknown failures are investigated, and the resulting coherent candidate still requires project-owner review followed by the ordinary exact-head merge gate.\n\nMake the boundary visible in PLAN rather than leaving the mode implicit in chat history. A compact form is enough:\n\n```text\nFast Track status — ACTIVE\nScope: <delegated coherent work>\nDeferred ceremony: <what is intentionally batched>\nExit: <owner ends it or named coherent review boundary>\n\n... work/checkpoints ...\n\nFast Track status — CLOSED\nResult/checkpoint: <where normal cadence resumes>\n```\n\nDo not invent a historical start time after the fact. If a Fast Track is already under way when this convention is adopted, record that it is active now, its current scope, and its exit condition. The important property is recoverable mode state, not timestamp theatre.\n\n## 4. What automated verification proves and what it does not\n\nA green CI or local verification run proves only that the checks configured by the project passed on that exact revision.\n\nIt does **not** by itself mean:\n\n- the product decision is good;\n- the architecture is appropriate;\n- the documentation is pleasant to use;\n- semantic LLM output is correct;\n- the project owner approved the result.\n\nThose remain human review questions.\n\nDuring project-owner review, automation may therefore still be red when the remaining failure is understood and explicitly disclosed — for example, intentionally stale generated output after authored source changed. Unknown failures still need investigation; \"review can happen before green\" is not permission to ignore unexplained breakage.\n\n## 5. Keep obsolete verification work cheap\n\nWhen the project's CI supports cancellation/concurrency, prefer cancelling obsolete runs after a newer commit arrives on the same review branch. An older run that can no longer become the merge head has little value unless it is needed to diagnose a specific failure.\n\nThe strict requirement belongs to the **merge gate**: after project-owner approval, the exact head intended for the accepted branch must complete the project's full required verification.\n\n## 6. Review-ready boundary\n\nA block can be handed to the project owner for review when:\n\n- the intended product/documentation structure is present and understandable;\n- completed PLAN items are checkpointed honestly;\n- relevant focused tests have run far enough to expose obvious mistakes;\n- known CI failures or generated drift are explained rather than hidden;\n- the review description tells the owner what changed, what deserves attention, and what remains technical finalization.\n\nThe reviewer should be able to judge the **large line** without waiting for repeated expensive finalization cycles that may be invalidated by the next review correction.\n\n## 7. Merge-ready boundary\n\nAfter the project owner explicitly approves the reviewed result, finish the mechanical publication gate defined by the project:\n\n- apply any final approved corrections;\n- regenerate or package only the derived outputs affected by the final authored state;\n- run the complete required verification on the exact current head;\n- require zero generated drift when generated canonical output is part of the repository contract;\n- inspect the final diff for accidental temporary or placeholder files;\n- update the review description with the exact merge-ready head and relevant verification evidence when useful.\n\nOnly then merge to the accepted branch.\n\nMerge-ready is not the final recovery checkpoint. The merge creates new repository facts — most obviously the actual merged state and sometimes a new squash/merge commit identity — that could not be checkpointed honestly on the pre-merge branch.\n\n## 8. Close the accepted baseline after merge\n\nImmediately after a reviewed change has been merged, and **before starting the next coherent development block**, reconcile durable status surfaces that were necessarily written from the pre-merge point of view.\n\nAs applicable:\n\n1. verify the actual merged change/state from repository metadata;\n2. mark the completed merge outcome in `PLAN.md` when the preceding block tracked it explicitly;\n3. update `STATE.md` or the project's equivalent current-state document to the newly accepted baseline and next real focus;\n4. update README/CHANGELOG status text when the merge made it stale or incomplete;\n5. correct the merged review description when it still contains live wording such as \"open\", \"not merged\", or \"current review candidate\" while preserving historical review evidence;\n6. search the small set of status/navigation documents for old branch, review, or baseline wording so another stale surface is not silently left behind.\n\nKeep this checkpoint narrow. It records facts created by the just-completed merge; it is not a place to start the next feature or to smuggle in a new semantic decision.\n\nIf the checkpoint itself discovers that a real product, architecture, or workflow change is necessary, stop treating that part as bookkeeping: record a normal coherent development block in PLAN and review it normally.\n"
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
      "sha": "124440f4a2ed17d7bfbf265ac2936fa38695e6699069acc94f19f38a92b4351f",
      "text": "# Python runtime version provenance\n\nUse this pattern when a Python CLI is actively tested from editable Git checkouts and the release version alone is too ambiguous.\n\nThe goal is to keep two identities separate:\n\n- **Release version** — the stable package/release baseline, for example `0.10.0`.\n- **Development provenance** — the exact checkout currently executing, for example `issue-79-version-provenance@23d1c69` or `main@f2d3679, dirty`.\n\nThe commit SHA is the immutable identity. The branch/ref is only human orientation.\n\n## Recommended output\n\nSource/editable checkout:\n\n```text\ntoolname 0.10.0 (feature/my-change@abc1234)\n```\n\nDirty checkout:\n\n```text\ntoolname 0.10.0 (feature/my-change@abc1234, dirty)\n```\n\nDetached checkout, for example in CI:\n\n```text\ntoolname 0.10.0 (detached@abc1234)\n```\n\nInstalled release artifact without an enclosing Git checkout:\n\n```text\ntoolname 0.10.0\n```\n\nDo not encode the branch into the release version and do not bump the release version merely because another development branch exists.\n\n## Keep one release-version source\n\nFor a normal `pyproject.toml` project, keep the canonical release version there:\n\n```toml\n[project]\nname = \"toolname\"\nversion = \"0.10.0\"\n```\n\nDo not duplicate the literal version in `version.py`. In a source/editable checkout, read `pyproject.toml` so a pulled version change is visible immediately without reinstalling. For an installed artifact, fall back to `importlib.metadata.version()`.\n\n## Small dependency-free implementation\n\nAdapt the distribution name and project-root detection to the project:\n\n```python\nfrom __future__ import annotations\n\nimport subprocess\nimport tomllib\nfrom importlib.metadata import PackageNotFoundError, version as distribution_version\nfrom pathlib import Path\n\n_DISTRIBUTION_NAME = \"toolname\"\n\n\ndef _project_root(start: Path | None = None) -> Path | None:\n    current = (start or Path(__file__)).resolve()\n    if current.is_file():\n        current = current.parent\n\n    for candidate in (current, *current.parents):\n        pyproject = candidate / \"pyproject.toml\"\n        if not pyproject.is_file():\n            continue\n        try:\n            project = tomllib.loads(pyproject.read_text(encoding=\"utf-8\")).get(\"project\", {})\n        except (OSError, tomllib.TOMLDecodeError):\n            continue\n        if project.get(\"name\") == _DISTRIBUTION_NAME:\n            return candidate\n    return None\n\n\ndef _pyproject_version(root: Path) -> str | None:\n    try:\n        project = tomllib.loads((root / \"pyproject.toml\").read_text(encoding=\"utf-8\")).get(\"project\", {})\n    except (OSError, tomllib.TOMLDecodeError):\n        return None\n\n    value = project.get(\"version\")\n    return value if isinstance(value, str) and value else None\n\n\ndef release_version(project_root: Path | None = None) -> str:\n    root = project_root or _project_root()\n    if root is not None:\n        value = _pyproject_version(root)\n        if value is not None:\n            return value\n\n    try:\n        return distribution_version(_DISTRIBUTION_NAME)\n    except PackageNotFoundError:\n        return \"unknown\"\n\n\ndef _git(root: Path, *args: str) -> str | None:\n    try:\n        completed = subprocess.run(\n            [\"git\", \"-C\", str(root), *args],\n            check=False,\n            capture_output=True,\n            text=True,\n            encoding=\"utf-8\",\n            errors=\"replace\",\n            timeout=2,\n        )\n    except (OSError, subprocess.TimeoutExpired):\n        return None\n\n    if completed.returncode != 0:\n        return None\n    return completed.stdout.strip()\n\n\ndef git_provenance(project_root: Path | None = None) -> str | None:\n    root = project_root or _project_root()\n    if root is None or not (root / \".git\").exists():\n        return None\n\n    commit = _git(root, \"rev-parse\", \"--short=7\", \"HEAD\")\n    if not commit:\n        return None\n\n    branch = _git(root, \"symbolic-ref\", \"--quiet\", \"--short\", \"HEAD\") or \"detached\"\n    status = _git(root, \"status\", \"--porcelain\", \"--untracked-files=normal\")\n\n    result = f\"{branch}@{commit}\"\n    if status:\n        result += \", dirty\"\n    return result\n\n\ndef display_version(project_root: Path | None = None) -> str:\n    release = release_version(project_root)\n    provenance = git_provenance(project_root)\n    return f\"{release} ({provenance})\" if provenance else release\n\n\n__version__ = release_version()\n```\n\nThis intentionally shells out to Git only when version/provenance is requested. Normal program operations should not pay that cost.\n\n## argparse integration\n\nA custom action lets `--version` compute the checkout identity at invocation time instead of freezing it when the parser is constructed or the package is installed:\n\n```python\nclass _RuntimeVersionAction(argparse.Action):\n    def __call__(self, parser, namespace, values, option_string=None) -> None:\n        parser._print_message(f\"{parser.prog} {display_version()}\\n\", sys.stdout)\n        parser.exit()\n\n\nparser.add_argument(\"--version\", action=_RuntimeVersionAction, nargs=0)\n```\n\nKeep `--version` on stdout, matching normal CLI expectations.\n\n## Focused tests\n\nAt minimum verify:\n\n1. `release_version()` reads the value from the checkout's `pyproject.toml`.\n2. A non-Git source tree returns the plain release version.\n3. A temporary Git repository returns `branch@short-sha`.\n4. A modified tracked file adds `, dirty`.\n5. Detached HEAD reports `detached@short-sha`.\n6. CLI `--version` exits successfully and writes to stdout.\n\nPrefer creating a real temporary Git repository in the test rather than mocking Git output; the behavior being tested is small and deterministic.\n\n## When not to create a shared library\n\nFor this pattern the code is deliberately small and project integration differs in distribution name, root detection, CLI framework, and test layout. Copying/adapting the reference is usually simpler than adding a runtime dependency.\n\nA shared library becomes worthwhile only if several projects need materially more behavior such as tag-derived release versions, build metadata injection, non-Git VCS support, or a centrally maintained compatibility contract.\n"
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
      "sha": "d4a218e41916fe83ffd2345744a0843cffd9c52ad7ba014d7f0fd1bb8889c9da",
      "text": "# Resilient filesystem cleanup — shared development method\n\nUse this reference whenever a project creates and later removes generated, scratch, staging, or other tool-owned directories. Windows antivirus scanners, IDE indexers, search services and concurrent processes can temporarily hold handles that prevent directory deletion; similar races are possible elsewhere. **Do not require users to disable antivirus protection.**\n\n## Contract\n\n1. **Own the scope.** Operate only below a specifically identified tool-owned root. Never recursively delete an unknown directory merely because it looks old. Never follow symlinks, junctions, or other reparse points.\n2. **Separate data from directory bookkeeping.** A missing authoritative file, invalid package manifest, or a directory with even one unexpected file is *not* an empty leftover. Preserve it and report an integrity/ownership error. An entirely **fileless** directory tree (including its nested empty directories) is different: it is safe to attempt to remove, but never pretend it was a valid package.\n3. **Remove in dependency order.** Finish any verified data move/publication before cleanup. Remove known disposable files only after their transaction is committed. For empty directories, traverse deepest-first and use **nonrecursive** `rmdir` on each; this cannot delete a concurrently created file.\n4. **Bounded retries.** Retry transient access/permission/sharing failures a few times with small increasing delays (e.g. 0, 50, 150 and 350 ms). Do not retry a nonempty directory as though it were a lock. Never wait indefinitely or force close another process's handle.\n5. **Benign leftovers.** If a truly empty tool-owned directory stays locked, keep it, optionally warn once, and retry during the next normal mutating maintenance/build. Read-only `check` must not clean up.\n6. **Resilience on read.** Directory enumeration and allocation must explicitly distinguish (a) valid immutable package, (b) recursively fileless orphan, and (c) nonempty invalid/corrupt package. Skip (b) for read-only inventory; reject (c). A blocked orphan may require a different unused storage token; do not overwrite it.\n7. **Tests.** Exercise normal deletion, simulated lock then success, lock exhaustion, repeated cleanup, a newly created file during deletion, nonempty corrupt content, and symlink/junction safety. Protect authoritative data even on partial failure.\n\n## Python reference pattern\n\nPut the implementation in **one project helper**, then call it everywhere instead of repeating `except OSError: pass`. For Python-based ContextCanon the runnable implementation lives in `src/contextcanon/fs_cleanup.py` (repository root; implementation detail, not a Topic Resource). The minimal nonrecursive primitive is:\n\n```python\nfrom pathlib import Path\nimport errno\nimport time\n\ndef try_rmdir(path: Path) -> bool:\n    for delay in (0, .05, .15, .35):\n        time.sleep(delay)\n        try:\n            path.rmdir()  # never rmtree: does not remove any files\n            return True\n        except OSError as error:\n            if error.errno in (errno.ENOTEMPTY, errno.EEXIST):\n                return False\n    return False  # benign only when this is known disposable directory state\n```\n\nBefore using it, verify the root/descendants are not links or reparse points. Never use this primitive to excuse a failed removal of committed/accepted data.\n\n## PowerShell reference pattern\n\n```powershell\nfunction Remove-EmptyOwnedDirectory {\n    param([Parameter(Mandatory)][string]$Path)\n    foreach ($delay in @(0, 50, 150, 350)) {\n        if ($delay) { Start-Sleep -Milliseconds $delay }\n        try {\n            # [IO.Directory]::Delete(path, $false) is nonrecursive.\n            [IO.Directory]::Delete($Path, $false)\n            return $true\n        }\n        catch [IO.DirectoryNotFoundException] { return $true }\n        catch [IO.IOException] {\n            if (@([IO.Directory]::EnumerateFileSystemEntries($Path)).Count -gt 0) { return $false }\n        }\n        catch [UnauthorizedAccessException] { }\n    }\n    return $false\n}\n```\n\nScope verification (including reparse points), error classification and logging belong in the shared project wrapper. If an entire staging tree may be locked, **prefer creating a fresh unique owned stage and leaving the old one for later cleanup** over making installation depend on deleting the previous stage. Never recycle a partially deleted tree.\n"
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
    "Aliases illustrative; no inferred compliance. Full local source retained; package metadata preserves group, rule body, rationale, topic targets and provenance.",
    "Resource bodies and carrier-recorded SHA-256 are retained; the connector returned UTF-8 text, not an independent byte-for-byte hash verification.",
    "Aliases from the preceding UX sketch are illustrative, not real canonical addresses. Rule IDs remain exact.",
    "No explicit overrides/removes are present in the selected package manifests. Resource list is the four known Topic targets, not an exhaustive historical carrier inventory."
  ],
  "docs": [
    {
      "path": "docs/S04-provenance.md",
      "text": "# S04 — engine-neutral provenance (#12)\n\nAccepted in PR #38 (`ee81597`, 2026-12-02); the owner verified the offline copy\nmigration on Speedy and inspected historical results and new empty tables in\nDataGrip. This is not a productive migration or live telemetry acceptance.\nSchema v10 extends the established v8/v9 histories without\nbackfilling engine identity, process ownership, session IDs or configuration.\nThe new tables have no historical rows. All original tables and columns\nremain; the old views remain available. Earlier pre-v8 compatibility\nmigration copies only previously recorded values into newly added columns.\n\n## Meaning of the new evidence\n\n- `backend_sessions`: Dispatcher-side recording context, not the external\n  engine's physical lifetime. The managed llama.cpp session references the\n  immutable legacy execution run (generated launch intent). Attached Strata\n  has its own observation session and **NULL** legacy and engine run IDs.\n  A Dispatcher restart creates a new observation session, not a claimed engine\n  restart. A session ID is reused for requests within one session; registration\n  of the same identity is idempotent. The endpoint is the configured\n  routing target; Dispatcher platform and machine GUID refer to the observer,\n  not necessarily the remote engine's OS or machine.\n- `backend_lifecycle_events`: observed Dispatcher actions and process outcomes\n  (launch requested, spawn success/failure, exit, stop/switch/shutdown request,\n  early exit; listener log when recognized), attach open/close and explicit\n  HTTP discovery. Attachment closure is not native shutdown. A missing exit\n  event after forced termination is unknown, not a successful stop.\n  Source and collection timestamps are distinct; source time stays NULL\n  unless independently supplied. No new polling.\n- Existing `execution_runs` contains generated CLI/startup parameters and\n  preset hash/content. `v_engine_model_config` distinguishes compiled model\n  intent, generated args in single profile mode and logged router child args.\n  Historical argument source is unknown. Engine-logged arguments are not proof\n  that every option was honored. In S03 the consumed attach-file SHA-256\n  identifies the exact loaded artifact; the system does not pretend this\n  proves the original role declaration or actual native configuration.\n  `v_engine_configuration` separates generated managed startup settings, the\n  safe loaded attach alias policy and known native facts from an explicit HTTP\n  probe. No raw attach credentials or request payloads are stored. A probe is\n  not evidence of applied per-request sampling parameters. S07 supplies the\n  canonical declared/generated LaunchPlan distinction; no missing declaration\n  is reconstructed.\n- `v_engine_requests`: original client safe controls, resolved alias policy,\n  prepared outgoing controls, forwarded controls only when upstream HTTP\n  headers were received, and separately nullable engine-observed parameters.\n  HTTP response is not proof the engine honored the controls; a failed transport\n  does not prove whether bytes reached the server. No payload capture; free-text\n  stop strings and arbitrary extension values are omitted. The existing\n  proxy summary remains a compatibility view. New outcomes distinguish\n  interrupted, transport error, HTTP error and complete response transport.\n  A hard kill before final audit may leave no request row; no inference is\n  reconstructed from missing data. Native usage is still recorded in the\n  existing request statistics where available.\n- `backend_metric_samples` is the engine-neutral storage contract for S05;\n  no native metric ingestion, polling, retention deletion or synthetic samples\n  are implemented here. Historical native inference and proxy rows are not\n  deduplicated or joined speculatively. Retain all data until explicit S06\n  backup/reconciliation/retention policy.\n\nAll S04 schema DDL and version changes execute inside one SQLite transaction.\nA newer schema is refused; failure rolls back the transition. No live DB\nshould be opened by the new Dispatcher before its own explicit backup and\ncut-over gate. The old executable is not a safe writer of a v10 database\n(it can reset user_version to 9); rollback uses the untouched pre-migration\ncopy, never a downgrade in place.\n\n## Repeatable offline migration review — no engines or keys\n\nFrom the existing separate review checkout, with the staged historical instance\noffline and unchanged:\n\n```powershell\nSet-Location 'C:\\Services\\AI\\Llama_Dispatcher-Test'\ngit fetch origin\ngit switch main\ngit pull --ff-only origin main\nuv sync --frozen\n$source = Join-Path (Get-Location) 'instances\\Speedy_Win\\data\\metrics.db'\n$copy = Join-Path (Get-Location) 'instances\\Speedy_Win\\data\\metrics.s04-review.db'\nuv run --frozen python scripts/s04_review_migration.py --source \"$source\" --destination \"$copy\"\n```\n\nThe destination **must not exist** (choose a new name for each repetition).\nThe script opens the source read-only, uses SQLite online backup to create a\nseparate file, verifies integrity, migrates that file to v10, compares every\noriginal column and row against the pinned source snapshot, checks unchanged\nforeign-key violations, verifies no fabricated provenance rows, reopens the\ncopy for an idempotence check and checks new views. It prints counts, never\nrow contents. Do not start Dispatcher from the review file or copy it over\nthe historical or productive DB. Failed review destinations must not be used.\nAn offline source avoids WAL shared-memory side effects.\n\nOpen only `metrics.s04-review.db` as a read-only SQLite data source in DataGrip.\nRefresh schema and inspect:\n\n```sql\nPRAGMA user_version;\nPRAGMA integrity_check;\nSELECT * FROM v_engine_runs ORDER BY timestamp DESC LIMIT 20;\nSELECT * FROM v_engine_requests ORDER BY request_id DESC LIMIT 20;\nSELECT * FROM v_engine_model_config LIMIT 20;\nSELECT * FROM v_engine_inference_metrics LIMIT 20;\nSELECT * FROM v_engine_sessions;\nSELECT * FROM v_engine_lifecycle;\nSELECT * FROM v_engine_configuration;\nSELECT * FROM backend_metric_samples;\n```\n\nOn the historical-only copy, the last four queries should be empty. Existing\nhistorical measurements remain visible, with unknown S04 evidence NULL.\nSend the sanitized console summary and any observations; no DB contents,\nprompts or keys are needed. No production migration, no history merge, no\nengine startup, no changes to S05–S10, updater or Swift.\n"
    },
    {
      "path": "docs/S03-strata-attach.md",
      "text": "# S03 — Strata HTTP attach (isolated review candidate)\n\n**Gate:** [#11](https://github.com/SomeSunlight/Llama_Dispatcher/issues/11).\nPrerequisites S00–S02 and the [PR #26](https://github.com/SomeSunlight/Llama_Dispatcher/pull/26) baseline are accepted.\nThis feature is **opt-in** and is **not** a Speedy/Caddy migration.\n\n## Ownership and configuration\n\nDispatcher proxies an **already running** Strata service over HTTP(S). There is\nno `Popen`, native engine launch, model download, restart, explicit autoload request,\ncalibration, unload, shutdown or child-process ownership in this path. Native Strata may still lazy-load its own model in response to inference, under its own externally managed configuration.\n`/stop` and `/switch` return 409 in attached mode. Native Strata remains\nconfigured and supervised elsewhere. Existing managed llama.cpp `serve`,\n`bench`, `eval`, and its S00–S02 proxy behavior remain unchanged.\n\nCreate a **private** UTF-8 JSON outside every Git repository; for example,\n`%LOCALAPPDATA%\\Llama_Dispatcher\\strata-attach.json` under Windows.\nThis example is an explicit temporary S03 attach configuration: full\nnative compilation/ensemble/profile unification is **not** claimed (S07).\n\n```json\n{\n  \"schema_version\": 1,\n  \"endpoint\": \"http://127.0.0.1:8080\",\n  \"credential_env\": \"STRATA_NATIVE_KEY\",\n  \"aliases\": {\n    \"agent\": {\n      \"model\": \"strata\",\n      \"parameters\": {\"reasoning_effort\": \"low\", \"temperature\": 0.2}\n    },\n    \"sparringpartner\": {\n      \"model\": \"strata\",\n      \"parameters\": {\"reasoning_effort\": \"high\", \"temperature\": 0.6}\n    }\n  }\n}\n```\n\nThe native model ID (`strata` here) must match the running endpoint's\n`GET /v1/models`; it is **not** a second model/process. The per-alias\n`parameters` fields are request-policy intent, not native startup arguments.\nUse the accepted S02 `enforce`, `default`, or `passthrough` identity policy.\nThe native credential is read from the named **environment variable** by\nDispatcher at startup, never from JSON or client-supplied headers.\n**Both** the S02 client authentication file (`DISPATCHER_CLIENT_CONFIG`)\nand a valid native credential environment variable are mandatory for attach\nstartup; the two credentials are independent. Do not place raw tokens in\nscripts, issue bodies, committed configuration, CLI arguments, or logs.\nSecure the private JSON and environment provisioning on the local machine.\n\nOnly loopback HTTP endpoints are allowed; remote endpoints require HTTPS.\nThe upstream does not follow redirects. No untrusted client authentication,\ncookie, identity or forwarding headers reach Strata. `reasoning_effort`\nand `chat_template_kwargs.enable_thinking` are mutually exclusive after\nclient/alias policy resolution; conflicting requests receive 400 rather than\nbeing silently modified. Arbitrary native request content (tools, messages,\nimages, supported extensions) is passed through, but not persisted in SQLite\nor diagnostics. Configure only verified native fields.\n\n## Laptop-first smoke (optional native model)\n\nStart Strata **yourself** on a non-production endpoint, with its normal\nnative launcher and a small supported model if your laptop can safely run it.\nDo not start Strata from Dispatcher. On Laptop/Windows PowerShell, after\nprivately provisioning S02 client tokens and the native key environment variable:\n\n```powershell\n$env:DISPATCHER_CLIENT_CONFIG = Join-Path $env:LOCALAPPDATA \"Llama_Dispatcher\\clients.json\"\nuv run --frozen python src/dispatcher.py serve --instance Laptop_Win --api-port 8001 --strata-config (Join-Path $env:LOCALAPPDATA \"Llama_Dispatcher\\strata-attach.json\")\n```\n\nIn WSL, use its own **independent instance**, environment variables, paths,\nruntime setup and running Strata endpoint; do not pretend that a Windows-host\nservice or credentials are automatically available in WSL. Test *simulated*\nGoose/Open WebUI identities first: real Goose/Open WebUI are not present on\nLaptop/Windows in this development window.\n\n- `GET /v1/models` reports **public aliases** from Dispatcher.\n- `GET /debug/strata` performs **read-only** `/health`, `/v1/status`,\n  `/v1/models` probes of the already-running endpoint. Unverified\n  capabilities remain unknown, not fabricated. All `/debug/*` routes\n  require S02 client authentication.\n- `POST /debug/preview` redacts prompt/tool/image content and shows\n  effective native model, injection and the selected client policy.\n- Test one nonstream and one stream chat/completions request with a distinct\n  S02 client token; inspect actual status, SSE framing, tool calls, reasoning,\n  vision payloads and audit records. Inspect SQLite with\n  `run_id = NULL`: **not** Dispatcher-launched.\n- Stop the externally managed **test** Strata yourself and verify Dispatcher\n  returns a coherent 503 without spawning it. The external owner alone\n  restarts it. A stopped/unloaded Strata might advertise auto-load; do not\n  conflate endpoint discovery with native model readiness.\n\n## Speedy real-HTTP acceptance (owner gate, 2026-11-01)\n\nRun this **locally in PowerShell 7 on Speedy/Windows**. Keep its existing\nnative Strata (127.0.0.1:8080) and direct Caddy route exactly as they are.\nUse a **separate clone/check-out of PR #27** and a **new private instance\n`Speedy_S03_Test`**, so the test does not touch existing Dispatcher instances\nor their SQLite databases. Only the test Dispatcher listens on 127.0.0.1:18001;\nneither it nor the smoke runner owns the already-running Strata process.\n\nThe smoke runner refuses remote/non-loopback Dispatcher URLs. For tests from\nthe laptop, use an SSH tunnel or the existing authenticated Caddy route only\nafter the local gate passes. Do **not** repoint production clients yet.\n\n### One-command smoke (recommended)\n\nIn PowerShell 7 on Speedy, work from a **separate checkout** of PR #27:\n\n```powershell\ngit clone --branch feature/s03-strata-attach-issue11 `\n    https://github.com/SomeSunlight/Llama_Dispatcher.git Llama_Dispatcher_S03\ncd Llama_Dispatcher_S03\nuv sync --frozen\n./scripts/s03_speedy_smoke.ps1\n```\n\nThe command securely asks for the **existing native Strata API key** if\n`STRATA_NATIVE_KEY` is not already set, discovers Strata's real model ID,\ngenerates an isolated, disposable S02 client token, starts its own loopback\ntest Dispatcher, performs *read-only* HTTP discovery/auth/policy checks and\nstops **only the test Dispatcher**. It leaves native Strata and Caddy alone.\n\nWhen that passes, explicitly opt into two small **real** Strata requests and\nSQLite verification:\n\n```powershell\n./scripts/s03_speedy_smoke.ps1 -Inference\n```\n\nA sanitized report is kept at `%LOCALAPPDATA%\\Llama_Dispatcher\\S03\\`.\nThis test may use Strata's existing model/VRAM/CPU, but does not launch,\nrestart, calibrate or change the native service. If its loopback port 18001 is\nalready occupied, stop only the *previous disposable test Dispatcher* or choose\nanother port via `-DispatcherPort 18002`. Do not stop the production Strata\nservice. Existing Speedy production routes stay unchanged.\n\n**The manual procedure below is optional.** Use it to inspect every stage,\nleave a test Dispatcher running for Goose/Open WebUI experiments, or control\nthe environment more precisely.\n\n### Manual step-by-step setup\n\nIn PowerShell, from the separate PR-branch checkout:\n\n```powershell\n# Set to your actual separate PR checkout on Speedy.\n$repo = (Get-Location).Path\n$private = Join-Path $env:LOCALAPPDATA \"Llama_Dispatcher\\S03\"\nNew-Item -ItemType Directory -Force $private | Out-Null\n\n# Reuse Strata's already-configured native API key, without printing it.\n# Only if this shell does not already have STRATA_NATIVE_KEY:\nif (-not $env:STRATA_NATIVE_KEY) {\n    $secret = Read-Host \"Existing native Strata API key\" -AsSecureString\n    $env:STRATA_NATIVE_KEY = [System.Net.NetworkCredential]::new(\"\", $secret).Password\n}\n\n# Discover the *real* Strata model ID; do not assume that it is 'strata'.\n$models = Invoke-RestMethod -Uri \"http://127.0.0.1:8080/v1/models\" `\n    -Headers @{ Authorization = \"Bearer $env:STRATA_NATIVE_KEY\" }\n$nativeId = $models.data[0].id\nif (-not $nativeId) { throw \"No native model advertised by running Strata.\" }\nWrite-Host \"Native model ID: $nativeId\"\n\n# A disposable S02 test identity: keep the token in an environment variable;\n# persist only its hash in the private client-auth JSON.\n$env:S03_SMOKE_CLIENT_TOKEN = [Convert]::ToHexString(\n    [Security.Cryptography.RandomNumberGenerator]::GetBytes(32))\n$bytes = [Text.Encoding]::UTF8.GetBytes($env:S03_SMOKE_CLIENT_TOKEN)\n$digest = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()\n$env:DISPATCHER_CLIENT_CONFIG = Join-Path $private \"s03-smoke-clients.json\"\n@{\n    schema_version = 1\n    clients = @(@{ id = \"s03-smoke\"; token_sha256 = $digest; policy = \"enforce\" })\n} | ConvertTo-Json -Depth 5 | Set-Content -Encoding utf8 $env:DISPATCHER_CLIENT_CONFIG\n\n$attach = Join-Path $private \"s03-smoke-attach.json\"\n@{\n    schema_version = 1\n    endpoint = \"http://127.0.0.1:8080\"\n    credential_env = \"STRATA_NATIVE_KEY\"\n    aliases = @{\n        agent = @{ model = $nativeId; parameters = @{ temperature = 0.2 } }\n    }\n} | ConvertTo-Json -Depth 6 | Set-Content -Encoding utf8 $attach\n\n# Keep the test server in an isolated background PowerShell process.\n# Stopping the Job stops only this test Dispatcher, not native Strata.\n$job = Start-Job -ScriptBlock {\n    param($root, $attachPath, $clientFile, $nativeKey)\n    $env:DISPATCHER_CLIENT_CONFIG = $clientFile\n    $env:STRATA_NATIVE_KEY = $nativeKey\n    Set-Location $root\n    uv run --frozen python src/dispatcher.py serve `\n        --instance Speedy_S03_Test --api-port 18001 --strata-config $attachPath\n} -ArgumentList $repo, $attach, $env:DISPATCHER_CLIENT_CONFIG, $env:STRATA_NATIVE_KEY\n```\n\nCheck that the Job remains running before sending requests:\n\n```powershell\nGet-Job $job\nReceive-Job $job -Keep\n```\n\nThe test instance directory and SQLite database are created under\n`instances/Speedy_S03_Test/data/metrics.db` by the Dispatcher; they do not\nbelong to the existing Speedy_Win production instance.\n\n**First:** read-only discovery/auth/policy tests and locally denied management\nroute, **no inference**:\n\n```powershell\n$db = Join-Path $repo \"instances\\Speedy_S03_Test\\data\\metrics.db\"\nuv run --frozen python scripts/s03_live_smoke.py `\n    --base-url http://127.0.0.1:18001 --alias agent\n```\n\n**Then, only when ready:** two tiny *real* Strata calls (nonstream and\nstreaming), followed by a read-only inspection of SQLite records for exactly\nthis test client and the selected alias:\n\n```powershell\nuv run --frozen python scripts/s03_live_smoke.py `\n    --base-url http://127.0.0.1:18001 --alias agent `\n    --client-id s03-smoke --db $db --inference `\n    --report (Join-Path $private \"s03-live-report.json\")\n```\n\nThe report records only codes, alias/model identity, selected policy, bounded\ntiming/event counts and sanitized SQLite metadata. It saves **no bearer key,\nprompt, tools or generated response content**. If a smoke check fails, report\nits error and the relevant **redacted** Strata/Dispatcher logs; do not paste\nprivate credentials.\n\nTo stop **only** the test Dispatcher:\n\n```powershell\nStop-Job $job\nReceive-Job $job -Keep\nRemove-Job $job\n```\n\nThe direct Caddy /strata/v1 route remains untouched. Before a production\ncutover, separately test the real Goose/Open WebUI endpoints, client\ncredentials, long reasoning/tool traces, SSE cancellation, vision and actual\nnative behavior/response quality. Two tiny chat calls are necessary evidence\nfor HTTP attach, **not** complete production acceptance.\n\n## Existing Caddy gateway trial for real Goose on Laptop/WSL (2026-11-02)\n\nThe owner's working Caddy already has a separate `/v1/*` Dispatcher upstream\non loopback port **8001**, and a **direct** `/strata/v1/*` native Strata route\non **8080**. Goose can use the already established HTTPS address; a new public\nroute, SSH tunnel or forwarding port is **not** required.\n\n**One necessary adjustment:** Caddy's old Dispatcher block explicitly had\n`header_up -Authorization`, removing its validated Bearer header before\nDispatcher. In S02 mode that produces HTTP 401. Caddy must instead forward\nthe validated Authorization header *only* to the S03 Dispatcher. This is a\ntemporary **single shared** `home-gateway` client identity: existing Goose,\nOpen WebUI and other callers using that shared key cannot yet be\ndistinguished as separate clients. Do not invent identities based on\nUser-Agent or `X-Client-ID`. A later separate S02/Caddy multi-client\ncredential migration will be a distinct owner gate.\n\n**Important Caddy security:** `{$SPEEDY_API_KEY}` in the current Caddyfile\nis substituted from the **reload command's environment**, not magically\ninherited from the already-running Caddy process. Reloading by hand without\nprovisioning the key can silently change or disable the gateway's Bearer\ncheck. The opt-in script below decrypts the owner's existing DPAPI secret\n*in memory*, sets the necessary environment for validate/reload, and\nverifies Caddy's exact unauthenticated 401 before considering the\ntransition successful.\n\n### A. Speedy, PowerShell 7.4 — own console, leave running\n\nOpen a **separate S03 PR checkout**; the existing Strata/Caddy must already\nbe running as before. Confirm the old process is **not** listening on port\n8001; the new script explicitly refuses an occupied port and never kills\nit:\n\n```powershell\n./scripts/s03_speedy_gateway.ps1 -DpapiKeyFile 'C:\\Caddy\\speedy-api-key.dpapi'\n```\n\nThis creates private **local** JSON under\n`%LOCALAPPDATA%\\Llama_Dispatcher\\S03\\gateway\\`, hash-only S02 client\ncredential configuration, and a separate `Speedy_S03_Stage` instance/\nSQLite database under the isolated PR checkout. The native API key is\nrecovered from the existing DPAPI secret (same Windows account), passed\nonly via process environment, and not persisted in JSON. The dispatcher\nruns on `127.0.0.1:8001`, independently of Strata. The default public\nalias is `agent`; it maps to Strata's actual `/v1/models` ID.\n\nThe test identity uses `passthrough` and **no extra alias sampling\nparameters** so Goose's previously working direct-Strata generation\nsettings are not silently overridden. In later tests, introduce a separate\npolicy-controlled alias; do not add low `max_tokens` overrides to a\nreasoning model. The S03 one-shot smoke already separately exercises\n`enforce` and audit traces.\n\n### B. Speedy, second PowerShell — inspect then explicitly apply Caddy edit\n\nThis script changes **one** upstream header directive and preserves the\noriginal upstream 8001, both routes, and the current DuckDNS token\nunchanged in content (the file may be re-encoded as UTF-8). It **never commits, prints or\nuploads** the user's Caddyfile or API keys. Dry-run first:\n\n```powershell\n./scripts/s03_caddy_gateway.ps1 -Caddyfile 'C:\\Caddy\\Caddyfile'\n```\n\nOnly when the staged S03 Dispatcher is running on 8001:\n\n```powershell\n./scripts/s03_caddy_gateway.ps1 `\n  -Caddyfile 'C:\\Caddy\\Caddyfile' `\n  -CaddyExe 'C:\\Caddy\\caddy_windows_amd64_custom.exe' `\n  -DpapiKeyFile 'C:\\Caddy\\speedy-api-key.dpapi' `\n  -ApiBaseUrl 'https://YOUR-EXISTING-DOMAIN' -Apply\n```\n\nThe script makes a timestamped **LOCAL** Caddyfile backup, validates and\nreloads only with the secret available, and checks Caddy's 401 anonymous /\n200 authenticated `/v1/models` behavior. If validation/reload or that\nverification fails it restores the previous Caddyfile and attempts to\nreload the old configuration. The Caddy backup may include an actual DNS\ntoken; keep it out of Git and review external shares carefully.\n\n### C. Laptop/WSL — real Goose acceptance\n\nContinue using the **existing Caddy HTTPS host**; configure Goose's\nOpenAI-compatible provider through `aiw goose configure` (native Goose\nsettings inside the existing container) to use the **existing**\n`https://YOUR-EXISTING-DOMAIN/v1` path rather than direct\n`/strata/v1`. Select the **public Dispatcher alias `agent`**, not\nStrata's internal model ID. Reuse the current **gateway Bearer secret**\nthat was already used for authorized HTTPS calls; do not paste it into\nGitHub or reports.\n\nFor a meaningful owner gate, execute a **representative Goose task with\ntools**, compare the actual outcome to the known working direct Strata\npath, and inspect the *separate staging instance's* `metrics.db` for\nclient ID `home-gateway`, native target, `run_id=NULL`, request policies,\nstatuses, tokens and SSE behavior. The shared key **cannot establish**\nthat each row came specifically from Goose. Real per-client attribution\nrequires distinct credentials in a later gate.\n\n### Rollback / limits\n\nTo retain the working direct route, Goose can immediately be pointed back\nto `/strata/v1`; the Caddy routing for that path never changes.\nThe stage Dispatcher is **foreground-only** in the first console: closing\nit or pressing Ctrl+C stops that listener, so `/v1` is then unavailable\nuntil the previous Dispatcher returns.\n\n**Before restarting any legacy unauthenticated Dispatcher on 8001, undo\nthe S02 Authorization forwarding.** Otherwise Caddy would pass its shared\nBearer secret into the legacy, potentially permissive proxy. The same\nCaddy script supports explicit and verified restoration:\n\n```powershell\n./scripts/s03_caddy_gateway.ps1 -Caddyfile 'C:\\Caddy\\Caddyfile' -Revert\n./scripts/s03_caddy_gateway.ps1 `\n  -Caddyfile 'C:\\Caddy\\Caddyfile' `\n  -CaddyExe 'C:\\Caddy\\caddy_windows_amd64_custom.exe' `\n  -DpapiKeyFile 'C:\\Caddy\\speedy-api-key.dpapi' `\n  -ApiBaseUrl 'https://YOUR-EXISTING-DOMAIN' -Revert -Apply\n```\n\nThis re-establishes the original `header_up -Authorization` while\nchecking Caddy's public 401 and the separately authenticated direct\nStrata route. It can run with the test Dispatcher stopped; it does not\nneed an active legacy backend. Only after this reversion, return\nto the accepted legacy start path.\n\nThis temporary foreground trial is intentionally **not**\nthe final persistent host supervisor. Do not run it as a Windows\nstartup task or replace the working Strata/Caddy start script.\nFull lifecycle management belongs to the AI Workstation's Process Compose\nintegration ([#34](https://github.com/SomeSunlight/ai-workstation/issues/34)).\n\n**Open questions for final acceptance:** distinct client identities, native\ntool/reasoning/vision behavior on long Goose jobs, Caddy streaming and\ndisconnect/cancellation, request and response content omission from logs,\nand operator recovery after errors. PR #27 should not merge or be treated\nas productive cutover before owner sign-off.\n\n## Automated review evidence\n\nNo native model is required for the deterministic tests:\n\n```bash\nuv run --frozen python -m unittest discover -s tests -v\nuv run --frozen python scripts/s00_verify.py --unit-only --label S03\n```\n\n`tests/test_s03_strata_contract.py` uses `httpx.MockTransport` for\nread-only probing, independent upstream credentials, two aliases, request\nreasoning collision, tool and image transparency, raw SSE framing/usage,\nHTTP status codes, 503 when offline, and control-route no-kill semantics.\nPrevious S00 tests intentionally pin the **different legacy llama.cpp**\nstatus/SSE behavior.\n\n## Unresolved owner gates, not CI success\n\nThe following are **not proven by mocked or small laptop tests**: native\nStrata model-specific reasoning semantics, a 131072-token context, long\ntool-using sessions, cancellation under load, effective vision behavior,\nperformance on Speedy, and the real Goose/Open WebUI/Caddy ingress.\nA successful S03 PR review cannot be represented as production cutover.\nSee the per-instance owner gates in PLAN §6.\n\n**Rollback:** stop only the test Dispatcher (not Strata); run the accepted\n`main` build with its original llama.cpp serve configuration, or retain the\ndirect Strata diagnostic Caddy `/strata/v1` route on Speedy. No schema\nmigration, native Strata settings or instance files are changed by the PR.\n\n## Separate S02 application keys before native host startup (review issue #41)\n\n**Review-only extension**: [multi-client S03 draft PR #30](https://github.com/SomeSunlight/Llama_Dispatcher/pull/30)\nallows a separately configured Windows AI Workstation host to start the\nS03 attached Dispatcher with a **pre-existing hash-only** S02 registry.\nIt never generates or transports original application keys.\n\nAn existing S03 launch with no additional input still creates a\nsingle `home-gateway` transitional identity. For the multi-client\npath, add either an absolute `-ClientConfig '<private-clients.json>'` argument\nto `scripts/s03_speedy_gateway.ps1`, or provide the *nonsecret*\n`DISPATCHER_CLIENT_CONFIG` environment variable before invoking the\nscript. If an explicit path is given, the path must exist and contain\nan S02 digest file; invalid/missing files **abort startup** rather than\ndowngrading to the old shared key. Generated S02 original keys and native\nStrata's protected key stay separate; the S03 script only **reads**\nthe external digest file, without rewriting it. Use separate client IDs\nfor each Goose/Open WebUI application and an optional imported legacy\nkey for rollback.\n\n### Offline Caddy preparation (no running services)\n\nThe previous Caddy gateway checked one old Bearer key for both Dispatcher\n`/v1/*` and direct native Strata `/strata/v1/*`, and stripped the\nclient Authorization header before proxying to Dispatcher. This blocks\nindependent S02 application identities.\n\nThe new private Caddyfile stage helper `scripts/s03_caddy_s02_stage.ps1`\nrequires the **exact reviewed topology**: an active `@unauthorizedAI`\nmatcher, two explicitly routed backends, the existing key on the direct\nnative Strata path, and the legacy stripped Dispatcher header. It changes\nthe matcher so **only direct `/strata/v1/*`** still requires the existing\ngateway key, and forwards the original application Authorization header\non Dispatcher `/v1/*`. Dispatcher itself MUST authenticate every S02\nclient and reject unknown/missing keys with HTTP 401.\n\nFor an operator-local installation, using the actual private absolute paths:\n\n```powershell\n# Read-only preview; nothing starts or changes:\n./scripts/s03_caddy_s02_stage.ps1 -Caddyfile '<private-Caddyfile>'\n\n# Only while the old Caddy is STOPPED; validates with the installed Caddy:\n./scripts/s03_caddy_s02_stage.ps1 -Caddyfile '<private-Caddyfile>' `\n  -CaddyExe '<actual-caddy.exe>' -DpapiKeyFile '<existing-gateway.dpapi>' -Stage\n\n# If rollback is required, also while Caddy is STOPPED:\n./scripts/s03_caddy_s02_stage.ps1 -Caddyfile '<private-Caddyfile>' `\n  -CaddyExe '<actual-caddy.exe>' -DpapiKeyFile '<existing-gateway.dpapi>' `\n  -Revert -Stage\n```\n\nStaging saves `<private-Caddyfile>.s02-before-multiclient`,\nvalidates the modified file with Caddy, and **does not reload or start Caddy**.\nA changed/unknown source, missing rollback file or any unrelated subsequent\nedits fail closed. Back up the old private launcher, old Caddyfile,\nWebUI persistent data and Dispatcher instance beforehand.\n\n**Do not consider this a live gateway validation.** After the owner's\ncontrolled four-service AIW start, confirm 401 for absent/invalid API\nkeys, 200 for each new valid S02 client on Dispatcher and HTTPS Caddy,\nand preserved old-key authorization on the direct `/strata/v1/*` path.\nVerify all three distinct `metrics_proxy_requests.client_id` values\nafter actual application requests. The source code has no private\ndomain, model, server account or secret baked in.\n\n\n## Two role aliases on the same native model (short-term S03 bridge)\n\nS03 can now expose `sparringpartner` and `agent` without starting\nanother model or implementing S07. The starter option\n`-RoleAliasesFile <absolute-private-role-file.json>` reads a\n**private, operator-authored** role-policy file. The public example\n[examples/s03-role-aliases.json](../examples/s03-role-aliases.json)\nhas no token, host-specific path or native model identifier.\nThe starter discovers the native Strata model on every start and\nmaps **both** aliases to that same model. Existing single-alias\ninvocations remain unchanged.\n\nThe template sets `sparringpartner` to\n`reasoning_effort: high` and `agent` to\n`reasoning_effort: none` with focused sampling, reflecting the *intention*\nof the earlier 3090 ensemble. This is **not** yet engine-neutral S07\nensemble compilation or Gemma/Strata behavior equivalence.\n\n**Important:** AIW's initially generated S02 clients use\n`policy: passthrough`; in that mode only alias-name/model remapping\noccurs — the Dispatcher deliberately does **not** inject role\nparameters. To apply role defaults for Goose, change the\n`goose-wsl` entry in the *private* AIW `services.yaml` to\n`policy: default` (client-supplied parameters still win).\nDo this only during an owner-approved stopped-service window,\nthen AIW **Manage application access keys → Prepare the\nDispatcher key-verification file** regenerates the same four\nSHA-256 credentials with the updated policy. Do **not** rotate or\nreissue original API keys. `policy: enforce` can be considered\nseparately when strict role overrides are needed.\n\n### Owner-controlled staging\n\n1. AIW **Run and monitor AI services → Stop all managed\n   services**. Confirm and check port ownership.\n2. In the *current Dispatcher review checkout*, pull latest and\n   copy `examples/s03-role-aliases.json` into a **new private**\n   location (e.g. the private AIW services directory).\n3. AIW **Set up or change this computer → Edit service startup\n   settings**. Append `\"-RoleAliasesFile\"` and the **absolute\n   private JSON filename** as two array items in\n   `dispatcher.arguments` of `native-host.json`. Do not edit the\n   generated `strata-attach.json`, which the S03 starter replaces\n   every time.\n4. Optionally change only Goose's private S02 policy from\n   `passthrough` to `default`, then use the existing AIW\n   **Manage keys → Prepare Dispatcher key-verification file**.\n5. AIW **Setup → Check / Apply edited settings**, check port\n   owners, then **Run and monitor → Start all enabled services**.\n6. Authenticate to `GET /v1/models` and verify both names.\n   Test a small Goose completion with each alias. Check actual\n   Dispatcher request-metric `client_model` and effective\n   parameters; client-supplied overrides under `default` win.\n   Existing client bearer secrets and HTTPS URL are unchanged.\n\nRollback: owned stop, remove the two `-RoleAliasesFile`\narray items, restore Goose's former policy if altered, re-render\nS02 registry and process definitions, check, then restart.\n**Never copy old Dispatcher program code over this checkout,\noverwrite either SQLite database, or launch legacy managed\nllama.cpp simultaneously.**\n"
    },
    {
      "path": "docs/runtime-ownership-contract.md",
      "text": "# Runtime ownership and LaunchPlan handoff (proposed architecture)\n\n**Status:** design proposal accompanying [PLAN.md](../PLAN.md), 2026-10-19. **Not implemented.** Existing behavior and owner-approved S00 baseline remain authoritative until each implementation gate is accepted.\n\n## 1. Responsibilities and transition\n\nThe Dispatcher is a **compiler of model/ensemble intent** and an **HTTP proxy/observer**, not the final OS process supervisor.\n\n- **Dispatcher owns:** existing model/engine/profile/ensemble resolution, native engine parameter mapping, logical aliases, per-client request policy, HTTP routing and inference-side telemetry.\n- **External manager owns:** whether and when a service is running; process PID/identity, child tree, restart/stop rights, readiness and OS resources. May use Process Compose or native OS facilities; tooling selection requires a Windows experiment.\n- **Native engine owns:** model packaging, runtime interpretation, calibration/optimizer decisions, supported endpoint behavior.\n- **Client owns:** requests to the Dispatcher (or, during phased rollout, existing direct Strata endpoint). No implicit lifecycle rights from an inference request.\n\nThe long-term Dispatcher operates **attach-only** to engine endpoints, with explicit no-kill semantics. The current llama.cpp managed-start paths are a *compatibility bridge* and remain untouched in S01; never remove them before a verified substitute and an explicit owner sign-off. The already running Speedy Strata must be attach-only from the first integration and keep its currently working Caddy access as a rollback path.\n\n### Health is not supervision\n\nA Dispatcher `/health` probe may answer whether an attached backend is usable for routing. It **must not** restart, schedule or kill that backend. If the backend vanishes, the Dispatcher records unavailable and reports an explicit proxy error; the external manager independently decides on restart according to its own policy.\n\n## 2. Candidate contract: LaunchPlan v1\n\nThe Dispatcher accepts an instance, ensemble, and machine-local roots, applies the **existing precedence rules**, validates native capabilities, and produces a deterministic, **secret-free** JSON plan. This is not the same as putting launcher settings into shared profiles.\n\nIllustrative proposed command (not implemented):\n\n```text\ndispatcher plan --instance Speedy_Win --ensemble <selected> --format json --model-root <local-root> --bin-dir <local-bin>\n```\n\nMinimal *illustrative* response (placeholders are not actual Speedy paths/flags):\n\n```json\n{\n  \"schema_version\": 1,\n  \"instance\": \"Speedy_Win\",\n  \"ensemble\": \"<selected>\",\n  \"plan_digest\": \"<sha256-of-normalized-plan>\",\n  \"services\": [\n    {\n      \"id\": \"engine-strata-primary\",\n      \"backend\": \"strata\",\n      \"argv\": [\"<absolute-strata-executable>\", \"--data-dir\", \"<local-strata-data-dir>\"],\n      \"cwd\": \"<local-working-directory>\",\n      \"env_refs\": [\"STRATA_PRIVATE_KEY\"],\n      \"endpoint\": \"http://127.0.0.1:8080\",\n      \"readiness\": {\"method\": \"GET\", \"path\": \"/v1/models\"},\n      \"generated_artifacts\": [],\n      \"desired\": {\"role\": \"inference-engine\"}\n    }\n  ],\n  \"aliases\": [\n    {\"public_alias\": \"agent\", \"service_id\": \"engine-strata-primary\"}\n  ]\n}\n```\n\n**Not final schema:** fields, versioning and engine-specific execution details require S07 tests. For Strata preserve its native `--data-dir`, model directories and valid JSON/config files instead of fabricating llama.cpp-compatible flags. For llama.cpp preserve existing router INI and engine flags and the exact chosen executable. `argv` is an **array** and must never be shell-interpolated.\n\nPlan includes:\n- executable + argv (ordered), working directory, **credential references** (not secret values), environment policy and resolved platform-specific paths;\n- expected endpoints, readiness/capability probes, generated non-secret artifact path + digest and stable plan identity;\n- a representation of aliases/routing distinct from real physical processes (proxy-only aliases **do not** start extra engines);\n- explicitly declared resource hints where known; **unknown** values must not become invented RAM/VRAM guarantees.\n\nPlan excludes:\n- tokens, API keys, client prompts/results and private model content;\n- OS-specific process ownership decisions, restart-policy defaults, background supervision logic;\n- side effects (no process start, engine model download, calibration, Caddy reload or DB migration during compilation).\n\n## 3. Execution report: independent, observed facts\n\nAfter executing a plan, the supervisor can publish a **run receipt**, again without secrets. Candidate fields:\n\n```json\n{\n  \"schema_version\": 1,\n  \"plan_digest\": \"<sha256-of-normalized-plan>\",\n  \"service_id\": \"engine-strata-primary\",\n  \"owner\": \"local-ai-services\",\n  \"process_id\": 12345,\n  \"process_start_time_utc\": \"<observed-timestamp>\",\n  \"endpoint\": \"http://127.0.0.1:8080\",\n  \"readiness\": \"ready\",\n  \"observed_executable\": \"<absolute-executable>\",\n  \"observed_command_digest\": \"<hash>\",\n  \"observed_engine_version\": null\n}\n```\n\n**An attached run is never recorded as launched by Dispatcher**. Attach can work even without this receipt (as it does for today's direct Strata setup); provenance should show `source=attached-observed` and unknown lifecycle details where necessary. Do not trust a PID alone for ownership: verify creation time and executable/config identity. Windows and WSL are separate operating contexts; PID and system path values are not portable identifiers.\n\n## 4. Configuration ownership and precedence\n\nPreserve current `defaults → engine → profile → ensemble → explicit CLI overrides` rule. Machine-local executable/model/data roots arrive as runtime inputs to plan compilation, without leaking `C:\\\\` or `/mnt/c/` into shared profiles.\n\n- Profile stores model-specific inference intent.\n- Engine layer stores backend/hardware-level intent (including native engine-specific environment settings), but not secrets.\n- Ensemble identifies *physical backend instances* and *logical public aliases*. Multiple aliases may refer to one already-running Strata process.\n- External manager profile config stores process scheduling, service autostart, monitoring, CPU priority and resource-admission rules. **It must not reproduce model generation/ensemble parameters.**\n- Native Strata settings belong to Strata and must survive pass-through and updates without accidental rewriting.\n\nPer-client sampling/reasoning policy is applied to **requests by Dispatcher**, not baked into OS start commands unless an engine-native startup option actually owns that property.\n\n## 5. Testing and release boundaries\n\n### S01–S03 first, without external supervisor dependency\n\n1. Preserve S00 unit and manual-regression behavior, including existing llama.cpp managed-serve.\n2. Verify attached Strata capability, streaming/SSE framing, tool call data, long reasoning, cancellation, image payloads, and correct explicit errors.\n3. Protect incoming Goose/Open WebUI clients with separately attributable authentication before replacing the direct Caddy route.\n4. Confirm non-invasive attachment: no Strata restart, no modified native configuration, no unknown parameter suppression or silent model change.\n5. Allow Caddy diagnostic direct-route rollback until accepted production proxy cutover.\n\n### S07–S08 integration later\n\n1. Golden tests for compiler output deterministic across repeated invocations and stable equivalent configs.\n2. Negative tests for missing root, invalid config, mismatched capability, altered native file and credential leakage; `plan` compilation never starts a service.\n3. Manager starts process; Dispatcher attaches and independently validates backend. Verify attached process cannot be killed by Dispatcher API/CLI.\n4. Record declared plan, observed receipt and effective native engine data separately. Mismatches are surfaced without invented equivalence.\n5. Verify supervisor recovery and RAM/Windows commit/VRAM admission on Speedy; test path portability under WSL separately.\n6. Transition the current llama.cpp managed mode only in a standalone, owner-approved migration; preserve rollback on every machine.\n\n## 6. Explicitly out of scope\n\n- Writing a second cross-platform supervisor inside Dispatcher.\n- Forcing slow laptop inference into a production requirement; the laptop is a client of Speedy where appropriate.\n- Replacing validated Strata native calibration, packaging or existing Caddy security.\n- Launching MCP tools as arbitrary shell commands from an unrestricted LLM request.\n- Deploying a particular supervisor before compatibility and graceful-stop tests pass.\n\nRelated issues: [#8](https://github.com/SomeSunlight/Llama_Dispatcher/issues/8), [#9](https://github.com/SomeSunlight/Llama_Dispatcher/issues/9), [#11](https://github.com/SomeSunlight/Llama_Dispatcher/issues/11), [#15](https://github.com/SomeSunlight/Llama_Dispatcher/issues/15), [#16](https://github.com/SomeSunlight/Llama_Dispatcher/issues/16), [#18](https://github.com/SomeSunlight/Llama_Dispatcher/issues/18).\n"
    }
  ],
  "dependencies": [
    {
      "provider": "src/dispatcher_core.py",
      "consumer": "src/dispatcher.py",
      "kind": "Python import",
      "status": "observed"
    },
    {
      "provider": "src/runtime_paths.py",
      "consumer": "src/dispatcher.py",
      "kind": "Python import",
      "status": "observed"
    },
    {
      "provider": "src/database_manager.py",
      "consumer": "src/dispatcher_core.py",
      "kind": "Python import",
      "status": "observed"
    },
    {
      "provider": "src/inference_backend.py",
      "consumer": "src/dispatcher_core.py",
      "kind": "Python import",
      "status": "observed"
    },
    {
      "provider": "src/strata_attach.py",
      "consumer": "src/dispatcher_core.py",
      "kind": "Python import",
      "status": "observed"
    },
    {
      "provider": "src/client_policy.py",
      "consumer": "src/strata_attach.py",
      "kind": "Python import",
      "status": "observed"
    },
    {
      "provider": "src/client_policy.py",
      "consumer": "src/dispatcher_core.py",
      "kind": "Python import",
      "status": "observed"
    },
    {
      "provider": "src/dispatcher.py",
      "consumer": "README.md",
      "kind": "Documents behavior",
      "status": "proposed"
    },
    {
      "provider": "src/database_manager.py",
      "consumer": "README.md",
      "kind": "Documents behavior",
      "status": "proposed"
    },
    {
      "provider": "defaults/gemma.yaml",
      "consumer": "README.md",
      "kind": "Documents configuration",
      "status": "proposed"
    },
    {
      "provider": "src/provenance_schema.sql",
      "consumer": "docs/S04-provenance.md",
      "kind": "Documents schema",
      "status": "proposed"
    }
  ]
};
