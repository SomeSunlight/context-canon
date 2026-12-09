# ContextCanon GUI — candidate Context
<!-- ctx:node id="36ee5b9e-84c7-4c3c-a774-567e8f46110d" name="ContextCanon GUI" version="0.1.0-draft" -->

<!-- Research candidate only. The filename CONTEXT.src.candidate.md deliberately excludes it from legacy automatic build discovery. Not a published or accepted Node; no generated package or active import. -->

## Local Overview

The GUI makes the existing ContextCanon semantics understandable and pleasant to work with. A human can open an unfamiliar Context and understand what it is, what applies, where work stands and what to do next. The quick path from authored Context to official CONTEXT.md remains prominent. The user is not an administrator of a graph or an agent scheduler.

## Local Rules

### Orientation

- **Use the existing browser:** Use browser URLs, history, bookmarks and tabs. Do not reproduce browser chrome or Last visited in object documents.
  Why: A familiar navigation model needs no training.
  <!-- ctx:rule id="CCGUI-001" -->

- **Focus one Context:** Keep the current Context, its compact tree and the linked document in focus; provide independent combinable lenses and a Library for discovery.
  Why: Hide irrelevant complexity without hiding mandatory warnings.
  <!-- ctx:rule id="CCGUI-002" -->

- **Use the user's vocabulary:** Lead with the title, purpose, relevant state and next useful action; technical fields, raw edges and source identity belong behind optional details.
  Why: The GUI should explain the domain, not display a database.
  <!-- ctx:rule id="CCGUI-003" -->

- **Separate scope from views:** Offer Current Context and All loaded Contexts independently of composable semantic views and Raw Nodes/Raw Edges. Find an Issue or Decision across authorized loaded Contexts without knowing its owner; report incomplete coverage and preserve revision-specific occurrences.
  Why: The user should not need to know where knowledge lives before looking for it.
  <!-- ctx:rule id="CCGUI-013" -->

### Actionable help

- **Explain every actionable state:** Provide a discoverable explanation of the current state, other relevant states and how to move forward, with real prerequisite links and explicit authority or unavailable information.
  Why: Neither a human nor an LLM should be stranded by a status label.
  <!-- ctx:rule id="CCGUI-004" -->

- **Share process guidance:** Render human help and machine-readable guidance from a common descriptive catalog; use the authoritative Application API for validation and changes.
  Why: Avoid duplicate policy and competing state machines.
  <!-- ctx:rule id="CCGUI-005" -->

- **Make explanations secondary:** Use the same quiet information disclosure throughout the interface. Foreground status text; use a restrained state color or point when useful. Do not use question marks or action-menu ellipses as the explanation trigger. Support hover/focus hints, click/keyboard disclosure and readable names; reserve playful illustrations for inside help content.
  Why: The fact matters more than the help, but the help must be discoverable.
  <!-- ctx:rule id="CCGUI-012" -->

- **Explain difficult rules without changing them:** Offer optional plain-language explanations or examples linked to the precise Rule and revision, distinct from its Why and normative statement. Keep the compact export uncluttered.
  Why: People should understand governing knowledge quickly without weakening its precision or creating a second authority.
  <!-- ctx:rule id="CCGUI-014" -->

### Sources and views

- **Keep linked views and actual exports visible:** Show generated Markdown alongside the readable linked representation, with traceability to exact inputs.
  Why: The official files, not a GUI screenshot, are the portable LLM input.
  <!-- ctx:rule id="CCGUI-006" -->

- **Separate viewing from acceptance:** Opening or selecting a source, excerpt, interpretation or workspace entry does not import rules, grant authority or publish a change.
  Why: Exploration must be safe.
  <!-- ctx:rule id="CCGUI-007" -->

- **Keep originals and interpretations distinguishable:** Show exact excerpts in their original context and link independently authored interpretations, decisions and proposals back to stable source anchors.
  Why: Readers need to see what was actually said and what was inferred.
  <!-- ctx:rule id="CCGUI-008" -->

### Interaction architecture

- **Use shared domain operations:** GUI, CLI and optional MCP use the same typed operations and authoritative validation; retain UI preferences outside the domain graph.
  Why: Harness independence and deterministic semantics.
  <!-- ctx:rule id="CCGUI-009" -->

- **Make the simple path simple:** Optional work, learning and governance views may enrich but must not burden ordinary authoring, composition and export.
  Why: ContextCanon Light remains independently useful.
  <!-- ctx:rule id="CCGUI-010" -->

- **Make interactions accessible:** Use keyboard-accessible buttons/links, focus management, readable labels, status text in addition to color, and explicit loading/empty/error states.
  Why: Mouse hover alone and color alone cannot carry essential guidance.
  <!-- ctx:rule id="CCGUI-011" -->

## Local Topics

### Design and review the GUI

When changing GUI architecture, component responsibilities, navigation, source reading, or process help:

Required:
- Resource: `docs/architecture.md`
  <!-- ctx:resource id="CCGUI-ARCH" -->
<!-- ctx:topic id="CCGUI-TOPIC-ARCH" -->
