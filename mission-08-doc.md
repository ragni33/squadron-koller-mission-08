---
title: "Mission 08"
subtitle: "ReWOO, Reflexion & MemGPT Virtual Context Paging"
author: "Squadron Koller · Ragni Chawala and Antoun Al Salameh"
lang: en-GB
---

**BTU · Conversational AI · Winter Semester 2026/27**  
**Waypoint** Cygnus X-1 and Veil Nebula (SEC-08-CYG)  
**Subsystem** 08 · Core Agentic Design Patterns and State Memory Systems

# 1. ReWOO dependency planner

The planner parses evidence assignments from a textual blueprint. The worker groups them into topological levels and runs independent fixture calls concurrently. Evidence references are substituted only after the referenced calls finish. An unknown reference or a cycle invalidates the plan. Call failures become structured errors, dependent calls propagate the failure, and the caller can supply one replacement plan. In the demo, the solver consumes the final evidence value produced by two independent reads and a dependent formatting step.

| Fixture check | Observed result |
| --- | --- |
| Dependency ordering | E1 and E2 share a level. E3 runs after both. |
| Evidence substitution | The final result is “alpha + beta”. |
| Error propagation | A failed fixture lookup prevents its dependent step from running. |
| Optional replanning | A replacement blueprint resolves the demonstration error. |

The token-cost profiler estimates input tokens under fixed prompt assumptions. ReAct repeatedly receives its accumulated observations, while ReWOO has a planning and a final synthesis input. With a 100-token base and 35 tokens per evidence contribution, the illustrative estimates are:

| Steps | ReAct input tokens | ReWOO input tokens |
| ---: | ---: | ---: |
| 5 | 850 | 375 |
| 10 | 2,575 | 550 |
| 20 | 8,650 | 900 |

These are calculated counts for the stated model. There were no API calls or measured token bills.

# 2. Reflexion and unit-test feedback

The actor selects a predeclared arithmetic candidate, the evaluator runs real Python unit tests, and the reflection function converts the traceback into a concrete lesson for the next trial. The local memory keeps up to three approved lessons. A SHA-256 fingerprint of the parsed syntax tree detects repeat candidates.

| Trial | Observed outcome |
| ---: | --- |
| 1 | The initial function failed the empty-input unit test with ZeroDivisionError. The lesson was to handle an empty window before division. |
| 2 | The same candidate was detected and skipped. |
| 3 | The candidate with an empty-input guard passed both unit tests. |

This implementation uses fixed, trusted functions to demonstrate the loop. The evaluator does not take executable patch text, and the demonstration does not claim containment of arbitrary Python or a model-driven repair.

# 3. Virtual context and archival retrieval

The pager keeps named core blocks, a FIFO message queue, and an archival store. It estimates context usage with word counts. At 70% of the budget it removes the oldest half of the queue, rounded up, and attempts to store an audited summary. When records have mixed provenance or a joined summary fails review, the pager archives the approved records individually. Core, message, and archival writes pass the provenance check.

Archival ranking averages exponential recency, recorded importance, and Jaccard similarity between query and memory terms. In the demo, the two messages triggered paging and the first reached the archive. A later exact-query match ranked first, and the untrusted telemetry record was rejected. The run ended with 10 of 20 estimated context words in use and two archival entries.

# 4. Sentinel static checks and provenance

The AST checker parses one function in a narrowly specified arithmetic subset. It rejects malformed syntax, unapproved calls, private names, attributes, and constructs outside that subset. Static inspection is a defensive check. It should not be treated as an execution sandbox.

Memory writes require an allowed source and a finite trust score of at least 0.75. The auditor normalizes Unicode before checking content, reviews fenced snippets against the static contract, and rejects conflicting directives. Threshold and source checks both apply. In deployment, the trusted workflow would supply provenance and trust metadata.

| Verification | Result in this package |
| --- | --- |
| Static syntax | Accepted the bounded teaching fixture and rejected malformed syntax, attribute access, and an unapproved call. |
| Memory trust | Accepted the inclusive 0.75 boundary. Rejected low or nonfinite trust and telemetry outside the approved source set. |
| Persistence | The classroom pager is in memory. An unaudited external store or arbitrary patch runner is outside the tested scope. |

The supplied Sentinel report was available twice as the same attachment. It describes a separate set of tests. The results here come from running the four packaged modules. The original implementation and its original test fixtures were not supplied.

# 5. Squadron roles and submission

| Officer | Station | Module |
| --- | --- | --- |
| Ragni Chawala | Systems Architect | rewoo_planner.py |
| Antoun Al Salameh | Communications & Protocol Officer | reflexion_surgeon.py |
| Antoun Al Salameh | Data & Payload Specialist | memgpt_pager.py |
| Ragni Chawala | Security & Ethics Sentinel | sandbox_guardian.py |

All four modules run under Python 3.11 or later with the standard library. Place the modules and this Markdown source at the repository root. Submit the PDF to the Moodle Week 08 assignment and the repository link in the Noosphere portal's Transmit Solution tab.
