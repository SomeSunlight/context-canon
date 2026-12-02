// Read-only source-derived fixture; class, short numbers, status and change examples are illustrative.
export const fixture = {
  "source": "9b3ede3ce209f81d72c5db16b798add6424eefde",
  "nodes": [
    {
      "id": "dw",
      "title": "Development Workflow",
      "alias": "DW",
      "revision": "0.3.8-draft",
      "path": "External · accepted contract",
      "overview": [
        "Shared development workflow."
      ],
      "files": [],
      "external": true
    },
    {
      "id": "gh",
      "title": "GitHub",
      "alias": "GH",
      "revision": "0.1.9-draft",
      "path": "External · accepted contract",
      "overview": [
        "GitHub development infrastructure."
      ],
      "files": [],
      "external": true
    },
    {
      "id": "ld",
      "title": "Llama Dispatcher",
      "alias": "LD",
      "revision": "0.1.4-draft",
      "path": ".",
      "overview": [
        "Llama Dispatcher is an asynchronous orchestrator and OpenAI-compatible proxy for llama.cpp."
      ],
      "files": [
        "README.md",
        "pyproject.toml",
        "docs/runtime-ownership-contract.md",
        "docs/S04-provenance.md"
      ],
      "external": false
    },
    {
      "id": "code",
      "title": "Dispatcher Code",
      "alias": "DC",
      "revision": "0.1.3-draft",
      "path": "src/",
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
      "files": [
        "src/README.md",
        "src/dispatcher.py",
        "src/dispatcher_core.py",
        "src/database_manager.py",
        "src/client_policy.py",
        "src/inference_backend.py",
        "src/strata_attach.py",
        "src/runtime_paths.py",
        "src/init_db.sql",
        "src/provenance_schema.sql"
      ],
      "external": false
    },
    {
      "id": "defaults",
      "title": "Defaults",
      "alias": "DF",
      "revision": "0.1.3-draft",
      "path": "defaults/",
      "overview": [
        "Model defaults under defaults/<model>.yaml own hardware-agnostic sampling defaults.",
        "defaults/engine-templates/ contains copy/fallback templates; the Dispatcher does not use those templates directly when an instance-specific engine exists."
      ],
      "files": [
        "defaults/README.md",
        "defaults/gemma.yaml",
        "defaults/llama.yaml",
        "defaults/qwen.yaml",
        "defaults/engine-templates/cuda.yaml",
        "defaults/engine-templates/vulkan.yaml",
        "defaults/engine-templates/sycl.yaml"
      ],
      "external": false
    },
    {
      "id": "candidate",
      "title": "GitHub Local",
      "alias": "GHL",
      "revision": "Not loaded",
      "path": "Illustrative unbound candidate",
      "overview": [
        "Example of a discoverable candidate. No accepted link or live retrieval is implied."
      ],
      "files": [],
      "external": true
    }
  ],
  "rules": [
    {
      "id": "ONB-B97F676A25A3",
      "node": "ld",
      "num": 1,
      "title": "Keep configuration in its owning layer",
      "text": "Maintain each configuration fact once in the layer that owns it; do not put engine flags in profiles, model paths in engine files, or duplicate model sampling defaults. Shared instance configuration must not duplicate operating-system-specific runtime paths; launchers should supply machine-local binary and model roots explicitly, with environment variables only as documented optional fallbacks. Backend-specific process environment such as GPU-selection variables belongs in the engine configuration and is applied by Dispatcher when it launches llama.cpp rather than being required in the caller's shell. Instance repositories under `instances/<name>/` are user-owned independent Git repositories: Dispatcher core ignores their contents and must not register or manage them as Git submodules.",
      "why": "Clear ownership prevents conflicting configuration, repeated maintenance, and hidden ambient startup state.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-D855038AE157",
      "node": "ld",
      "num": 2,
      "title": "Configuration precedence",
      "text": "Configuration is deep-merged in this order: model defaults, instance engine defaults, profile, ensemble model entry; ad-hoc llama.cpp CLI overrides have highest priority.",
      "why": "A deterministic precedence order makes the effective llama.cpp configuration predictable.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-BEC5C7AA7DF9",
      "node": "ld",
      "num": 3,
      "title": "Use uv for project dependency and execution workflows",
      "text": "Manage dependencies with uv rather than direct pip, conda, or poetry commands, and run tests or project executions through uv run.",
      "why": "The project uses one dependency and execution workflow to keep environments consistent.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-B08B43994998",
      "node": "ld",
      "num": 4,
      "title": "Separate observed, declared, and unknown facts",
      "text": "Strictly separate observed, declared, and unknown facts.",
      "why": "Implementation and documentation should not turn assumptions into asserted project facts.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-1C62845C8746",
      "node": "ld",
      "num": 5,
      "title": "Configuration states intent",
      "text": "Configuration describes intent; code implements it, never the other way around.",
      "why": "Runtime transformation should follow explicit configuration instead of hidden code-side policy.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-55B57FDB7635",
      "node": "ld",
      "num": 6,
      "title": "Prefer small understandable changes",
      "text": "Prefer small, understandable changes.",
      "why": "Small coherent changes are easier to review, test, and reason about.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-CF84E4C6F53C",
      "node": "code",
      "num": 1,
      "title": "Canonicalize parameter names",
      "text": "Normalize parameter keys by removing leading dashes, replacing underscores with dashes, and mapping known shorthands or aliases to canonical long forms without leading dashes.",
      "why": "One canonical representation prevents silent mismatches across defaults, profiles, ensembles, CLI input, and telemetry.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-984989C18F45",
      "node": "code",
      "num": 2,
      "title": "Register new llama.cpp parameters",
      "text": "Add new llama.cpp parameters to PARAM_MAPPING in dispatcher.py when shorthand or spelling canonicalization is required.",
      "why": "The mapping is the explicit source for translating accepted aliases into canonical parameter names.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-A289C8E1C079",
      "node": "code",
      "num": 3,
      "title": "Dispatcher policy overrides managed client values",
      "text": "For parameters configured by the selected alias, Dispatcher policy overwrites client values; request parameters not managed by that alias pass through unchanged.",
      "why": "Central configuration must be authoritative without blocking unrelated OpenAI-compatible or future llama.cpp request fields.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-011D1E449CE4",
      "node": "code",
      "num": 4,
      "title": "Replace chat_template_kwargs as one policy value",
      "text": "When chat_template_kwargs is configured for an alias, replace the client object with the configured object rather than recursively merging it.",
      "why": "The runtime treats chat_template_kwargs as one Dispatcher policy value.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-42B7C96FD895",
      "node": "code",
      "num": 5,
      "title": "Preserve and log request transformation",
      "text": "Preserve client intent before transformation and log the request resolution and effective values after policy enforcement and optional target remapping.",
      "why": "Telemetry must show both what the client requested and what llama.cpp actually received.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-31FE7C306176",
      "node": "code",
      "num": 6,
      "title": "Do not duplicate prompt content in proxy telemetry",
      "text": "Exclude messages, prompt, and input from proxy parameter snapshots while retaining request control parameters.",
      "why": "Telemetry should capture request controls without duplicating conversation or prompt content.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": false,
      "implementation": "unknown"
    },
    {
      "id": "ONB-0683CD8DD4E6",
      "node": "code",
      "num": 7,
      "title": "Clients must use the Dispatcher proxy",
      "text": "In ensemble operation, clients must connect to the Dispatcher proxy rather than directly to the internal llama.cpp server.",
      "why": "Direct llama.cpp access bypasses virtual aliases, Dispatcher parameter injection, alias remapping, and proxy telemetry.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-E8D9548EEF1A",
      "node": "code",
      "num": 8,
      "title": "Execution runs are immutable historical headers",
      "text": "Do not modify an execution_runs record after it has been written.",
      "why": "execution_runs is the historical run header.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-A55465DE0A77",
      "node": "code",
      "num": 9,
      "title": "Record a runtime model instance in every mode",
      "text": "Record exactly one serve_model_instance even in Single Profile Mode.",
      "why": "Evaluations remain homogeneous between single-profile and ensemble modes.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-4C56740CAE0C",
      "node": "code",
      "num": 10,
      "title": "Validate FastAPI payloads",
      "text": "Validate external FastAPI endpoint payloads with Pydantic models or explicit validation.",
      "why": "External request data must be checked before it enters orchestration logic.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "verified"
    },
    {
      "id": "ONB-D8F736F7E29E",
      "node": "code",
      "num": 11,
      "title": "Keep orchestration non-blocking",
      "text": "Do not use blocking calls such as time.sleep or subprocess.run in the orchestrator; start subprocesses and consume their logs asynchronously.",
      "why": "Blocking calls would stall the asynchronous service.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-7C2D6BDA8E2A",
      "node": "code",
      "num": 12,
      "title": "Benchmark speed error is mandatory",
      "text": "metrics_bench.speed_error is mandatory.",
      "why": "Benchmark measurements should carry their uncertainty.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-1E18D00C3698",
      "node": "code",
      "num": 13,
      "title": "Perplexity error is mandatory when available",
      "text": "metrics_eval.perplexity_error is mandatory where available.",
      "why": "Evaluation measurements should carry their uncertainty when it can be computed.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-21DD5242E6FD",
      "node": "code",
      "num": 14,
      "title": "Repeated measurements require an error value",
      "text": "Do not record a measurement without an error value when repetitions are available.",
      "why": "Repeated measurements provide the information needed to report uncertainty.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-F1D506B24D9F",
      "node": "code",
      "num": 15,
      "title": "Make new behavior previewable before full operation",
      "text": "Make new features testable first with --compile-only or /debug/preview where applicable.",
      "why": "Configuration and request transformations should be inspectable before a full runtime path is exercised.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-67CE0D860DA2",
      "node": "code",
      "num": 16,
      "title": "Future schema evolution safeguards",
      "text": "For schema evolution, avoid destructive updates to existing measurement data, use PRAGMA user_version, and map migrations in a controlled manner in database_manager.py.",
      "why": "Measurement history must remain trustworthy across future schema changes.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "ONB-1BE2684D2D39",
      "node": "code",
      "num": 17,
      "title": "Store canonical DB keys and OpenAI JSON keys",
      "text": "Store parameter names in canonical dashed form in the database, but write OpenAI-compatible request JSON keys with underscores when forwarding to llama.cpp.",
      "why": "Internal canonicalization and the external OpenAI-compatible API use different naming conventions.",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "CCW-010",
      "node": "dw",
      "num": 1,
      "title": "Back every change with an Issue",
      "text": "Before implementation, framework-context, or substantial documentation changes, ensure an Issue records why the change exists; it may be brief.",
      "why": "",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "CCW-001",
      "node": "dw",
      "num": 2,
      "title": "Plan a coherent change block before editing",
      "text": "Before starting a new coherent development block, record a short purpose and checklist in the project's durable planning surface; use `PLAN.md` when the project follows this workflow convention.",
      "why": "",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "CCW-002",
      "node": "dw",
      "num": 3,
      "title": "Checkpoint completed plan items immediately",
      "text": "When a listed step is actually complete, mark its `PLAN.md` checkbox `[x]` immediately rather than reconstructing completion at the end of a long session.",
      "why": "",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "CCW-003",
      "node": "dw",
      "num": 4,
      "title": "Keep recovery-critical knowledge in the repository",
      "text": "Put decisions, active constraints, accepted state, and next steps needed to resume work in repository documentation such as `PLAN.md`, `STATE.md`, or the project's equivalent rather than relying on chat history or model memory.",
      "why": "",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "CCW-007",
      "node": "dw",
      "num": 5,
      "title": "Resume recent explicit continuation without re-proving unchanged state",
      "text": "When the project owner resumes work after a short conversational interruption, explicitly says to continue, and reports no intervening repository changes, continue from the last established branch/PR state unless a repository operation gives evidence that it changed. Do not spend a new work cycle re-checking already established repository facts merely to prove that nothing happened.",
      "why": "",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "CCW-012",
      "node": "dw",
      "num": 6,
      "title": "Mark machine-significant Markdown explicitly",
      "text": "When Markdown is also parsed, compiled, extracted, or otherwise given machine-significant meaning, every field or wording whose value affects machine semantics must live in an explicitly marked machine structure rather than being inferred from ordinary presentation prose. Keep that machine significance recognizable in rendered and review surfaces; rendering may style or summarize the control structure, but must not make the machine/human boundary indistinguishable.",
      "why": "",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "CCW-015",
      "node": "dw",
      "num": 7,
      "title": "Render repository-local Markdown links URL-safely",
      "text": "When writing Markdown links to repository-local files or directories, keep the real filesystem path as the semantic source of truth but percent-encode the Markdown link destination as a URI path instead of embedding raw spaces or Markdown/URL-sensitive path characters.",
      "why": "",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "CCW-016",
      "node": "dw",
      "num": 8,
      "title": "Treat directory cleanup as best-effort, but authoritative data as strict",
      "text": "For tool-owned disposable directories, use a shared bounded-retry deletion method, tolerate empty leftovers from temporary filesystem locks, and retry later. Never follow links or remove unknown files; fail on missing or corrupt authoritative data. Follow the detailed method in `docs/filesystem-cleanup.md`.",
      "why": "",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "CCW-004",
      "node": "dw",
      "num": 9,
      "title": "Batch related edits before expensive final verification",
      "text": "For one coherent correction block, make the related authoring/code changes and run proportionate focused checks first; do not repeat the project's most expensive generated-output, integration, packaging, or full verification cycle after every micro-edit.",
      "why": "",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "CCW-009",
      "node": "dw",
      "num": 10,
      "title": "Use owner-approved Fast Track blocks without weakening the final gate",
      "text": "When the project owner explicitly approves a coherent implementation scope and says intermediate product review is unnecessary, mark the Fast Track as active in the durable PLAN with its scope and exit condition, keep recovery checkpoints and focused verification inside bounded work blocks, and defer repeated PR-description polish, full CI, generated-output regeneration, and other review ceremony until the coherent review candidate. When the Fast Track ends, record that closure before returning to ordinary review cadence.",
      "why": "",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "CCW-005",
      "node": "dw",
      "num": 11,
      "title": "Require exact-head green verification at the merge gate, not the first review gate",
      "text": "A coherent development block may be presented for project-owner review while understood and disclosed CI failures or generated drift remain. After explicit project-owner approval and before merging, require the exact current head to pass the project's complete merge-gate verification, including zero generated drift when generated canonical output is part of the project contract.",
      "why": "",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "CCW-013",
      "node": "dw",
      "num": 12,
      "title": "Prefer editable installs for repeated owner testing",
      "text": "When actively testing an installable Python tool from a development checkout, prefer one editable install (`uv tool install --editable .`) and pull subsequent revisions with Git rather than reinstalling each version, when the environment supports it.",
      "why": "",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "CCW-014",
      "node": "dw",
      "num": 13,
      "title": "Expose development provenance without micro-bumping releases",
      "text": "When an executable tool is tested from a changing Git checkout, keep its release version stable until a real release/version boundary, but make runtime version output identify the current VCS state with the branch/ref when available, commit identity, and dirty state. Treat the commit identity as authoritative and the branch/ref as human orientation; release artifacts without checkout metadata still report the canonical release version.",
      "why": "",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "CCW-011",
      "node": "dw",
      "num": 14,
      "title": "Expand change scope explicitly",
      "text": "Applicable Context constrains a task; it does not silently expand its writable scope.",
      "why": "",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "CCW-006",
      "node": "dw",
      "num": 15,
      "title": "Do not merge without explicit project-owner approval",
      "text": "Keep a review PR or equivalent change set open until the project owner explicitly approves the reviewed result.",
      "why": "",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "CCW-008",
      "node": "dw",
      "num": 16,
      "title": "Close the post-merge baseline checkpoint before new development",
      "text": "After a reviewed change is successfully merged into the accepted branch, reconcile the durable repository state that records the accepted baseline before starting the next coherent development block. Record the merge outcome in `PLAN.md`, update `STATE.md` or equivalent current-state documentation, and refresh README/CHANGELOG or review-status wording made stale by the merge when applicable.",
      "why": "",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    },
    {
      "id": "GH-001",
      "node": "gh",
      "num": 1,
      "title": "Use GitHub development objects",
      "text": "Manage workflow Issues, Pull Requests, reviews, checks/CI status, and merge state in the project's GitHub repository. Branches and commits remain ordinary Git objects; when a capable local harness is available, edit and test the local working tree directly rather than treating GitHub file APIs as a substitute filesystem.",
      "why": "",
      "cls": "Binding requirement",
      "available": true,
      "accepted": true,
      "implementation": "unknown"
    }
  ],
  "edges": [
    {
      "provider": "dw",
      "consumer": "gh",
      "kind": "Parent",
      "binding": "0.3.8-draft",
      "status": "accepted"
    },
    {
      "provider": "gh",
      "consumer": "ld",
      "kind": "Parent",
      "binding": "0.1.9-draft",
      "status": "accepted"
    },
    {
      "provider": "ld",
      "consumer": "code",
      "kind": "Parent",
      "binding": "0.1.4-draft",
      "status": "accepted"
    },
    {
      "provider": "ld",
      "consumer": "defaults",
      "kind": "Parent",
      "binding": "0.1.4-draft",
      "status": "accepted"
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
