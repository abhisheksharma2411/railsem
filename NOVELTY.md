# Novelty and prior art

Live search 2026-09-14.

## What is claimed

A **timed refinement check** for payment-rail adapters: rails and the interface
over them as timed transition systems, with three failure conditions separated
because they have three different fixes; and a **construction** for the largest
interface a given set of rails can honestly implement, verified rather than
asserted.

The load-bearing measurements are that two of twelve machines refine a
card-shaped interface, that one documented configuration is clean structurally
and wrong on the clock, and that the honest interface over six rail archetypes
offers two operations.

## What is NOT claimed

Not claimed: novelty in refinement checking or in timed automata. The technique
is standard; the object it is applied to is not. Not claimed: that our six rail
archetypes describe any specific provider — they are written from published
descriptions of rail classes and are labelled as ours throughout.

Not claimed: conformance. Whether a provider's implementation matches its own
documentation is a different question, and HoldSpec's suite is the instrument.

## Occupied ground, and how this differs

**Multi-rail adapter architecture** — described carefully in engineering
writing (Modern Treasury, Formance, Juspay), including the observation that
rails differ in settlement timelines, failure modes and reconciliation paths.

*Difference*: description without a checkable property. None of it states what
the interface promises in a form a provider could be checked against.

**Model checking payment protocols** — the security of the Lightning Network
has been model-checked with state-space reduction separating multi-hop
verification from single-channel implementation.

*Difference*: same family of technique, different object. That work checks a
protocol's security properties; this checks whether an adapter's interface is
honoured by the provider behind it.

**Agent payment protocol security** — a systematic threat analysis of AP2
cataloguing 48 threats across five attack families (arXiv:2608.23858), and a
security analysis of x402 (arXiv:2605.30998).

*Difference*: protocol-level security of how an agent authorises a payment,
not the adapter between a platform and a provider.

**Smart contracts generated from BPMN payment models** — notes that rails
differ substantially in semantics and execution guarantees depending on the
underlying rail.

*Difference*: that is this paper's premise. What is added is a check.

## Sibling papers

HoldSpec (P4) supplies the documented provider profiles half the corpus is
built from — the only externally-checkable input here, and the reason the
headline about documented card configurations is worth more than the one about
our archetypes. ReconStream (P5) treats settlement timing as correctness on the
reconciliation side. T8 supplies operation identity.

## Narrowing during the work

1. The safety condition was wrong at first: it counted any rail capability the
   interface lacked, including client-initiated ones the adapter never invokes.
   Under that reading the synthesised interface failed its own verification.
   Corrected to spontaneous events only, which is what a client actually
   observes.
2. Two rail profiles listed `settled` as terminal while refunds could still
   follow. Caught by the model validator rather than by a reviewer.
3. The rail archetypes alone would have been a paper about our own model. Half
   the corpus is now derived from documented profiles with provenance, and the
   paper says which results rest on which.
