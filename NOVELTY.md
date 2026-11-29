# Novelty and prior art

Prior-art references re-checked 2026-11-28 against arXiv, Crossref and the
IETF datatracker.

## What is claimed

- A **formulation of adapter refinement for payment rails**: client operations
  and spontaneous events treated asymmetrically, giving three failure kinds
  (safety, availability, timing) with different remedies, each reported with a
  counterexample trace.
- A **corpus with a declared taxonomy and per-parameter provenance**: six rail
  archetypes, five configurations derived from published Stripe and Adyen
  documentation, one synthetic configuration; every parameter of a documented
  machine marked documented (with quotation and context) or assumed.
- The **largest interface a set of machines admits**, within the finite model,
  constructed, verified sound, and tested maximal.
- Results: two of twelve machines refine; none of the five documented
  configurations does; one failure is visible only with a clock, conditional
  on an assumed value, and reported both ways.

## What is NOT claimed

- New theory. The untimed part of the relation is the alternating simulation of
  interface automata (de Alfaro and Henzinger, ESEC/FSE 2001; Alur, Henzinger,
  Kupferman and Vardi, CONCUR 1998). The timing condition is interval
  containment, far weaker than timed automata (Alur and Dill, TCS 1994) or
  timed interfaces (de Alfaro, Henzinger and Stoelinga, EMSOFT 2002).
- That the archetypes describe any specific provider.
- That any documented value holds outside its stated context.
- Conformance of any implementation to its documentation.

## Occupied ground, and how this differs

**Interface theories and refinement.** Interface automata, alternating
refinement, forward simulations (Lynch and Vaandrager, Inf. Comput. 1996).
*Difference*: we apply, not extend, them; the contribution is the payment
adapter as the object, the failure taxonomy, and the documented/assumed split.

**Supervisory control.** The supremal controllable sublanguage (Ramadge and
Wonham, SIAM J. Control Optim. 1987) is the classical "largest" construction.
*Difference*: ours prunes one candidate interface in a deterministic finite
model and tests maximality rather than deriving it.

**Model checking payment protocols.** Lightning Network security
(Grundmann and Hartenstein, arXiv:2505.15568), with refinement steps and a
time abstraction from timed automata. *Difference*: a protocol's security, not
whether an adapter's interface is honoured by the provider behind it.

**Agent payment protocol security.** AP2 (Aviv, Gandh, Bitton and Shabtai,
arXiv:2608.23858) and x402 (Ling et al., arXiv:2605.30998). *Difference*:
how an agent authorises a payment, not the adapter.

**Idempotency of retries.** The IETF Idempotency-Key header draft
(draft-ietf-httpapi-idempotency-key-header-09). Not modelled here.

## Sibling papers

HoldSpec (arXiv:2610.14419; software v1.0.4, 10.5281/zenodo.23226338)
supplies the provider profiles from which the five documented configurations
and the one synthetic configuration are built. ReconStream (arXiv:2610.14470)
treats lateness as a correctness property in streaming reconciliation.

## Narrowing during the work

1. The safety condition counted client-initiated rail capabilities the adapter
   never invokes; corrected to spontaneous events, after which the synthesised
   interface verifies.
2. Two archetypes listed `settled` as terminal while refunds could follow;
   caught by the validator.
3. v1.0.1 corrected the taxonomy (the synthetic profile had been counted as
   documented in v1.0.0), the provenance method, the HoldSpec pin, the
   onboarding sample and one margin claim. See EXPERIMENTS.md.
