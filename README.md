# RailSem

**The interface is a card interface.** Every payment platform puts one
interface over many providers — authorize, capture, capture_partial, void,
refund — and those five are a card rail's operations, because the card
integration was written first.

## What we checked

Rails and the interface as **timed** transition systems; refinement by
simulation search. Twelve machines: six rail archetypes, and six card
configurations derived from [HoldSpec](https://github.com/abhisheksharma2411/holdspec)'s
**documented** provider profiles — each capability carrying the documentation
URL and quoted sentence it was read from.

**Two of twelve refine a card-shaped interface.**

| | |
|---|---|
| availability failures | 20 — the interface offers what the rail can't do |
| timing failures | 8 — shapes line up, clocks don't |
| safety failures | 0 |

**One failure is invisible to any structural checker.**
`adyen_multiple_partial_captures` is clean on shape and wrong on the clock: its
authorization is documented valid for **10 days**, the interface promises 7.

## What an honest interface can promise

There's a largest interface every rail refines, and it's constructible:

| over | operations that survive |
|---|---|
| the interface as written | authorize, capture, capture_partial, refund, void |
| six **documented card configs** | authorize, capture, refund, void |
| six rail archetypes | **authorize, capture** |

Across *one payment method from two providers*, partial capture is already gone
— Stripe's default documents a single capture per authorization.

And blame is assignable, identically across 24 onboarding orders:

- `capture_partial` and `void` → lost to **ACH**
- `refund` → lost to the **instant rail**, and nothing else

Supporting an irrevocable rail costs the refund operation across the whole
interface. No adapter recovers it, because there is nothing to call.

## Renaming is not refinement

An ACH *return* and a SEPA *reversal* both look like a dispute. Presenting them
that way takes the corpus from 2 safety violations to **0** — and leaves 60 and
64 days of advertised window the event will never use. For SEPA the rename
fires *nothing*: no violation of any kind, and three different rights with three
different counterparties collapsed into one code path.

## Reproducing

```bash
make reproduce     # fetch HoldSpec, E1-E4, figures, paper, tests, claim check
make verify        # check every number in the paper against results/
```

## Layout

```
src/railsem/
  lts.py         timed transition systems, day intervals
  rails.py       six rail archetypes + the card-shaped interface
  documented.py  card machines derived from HoldSpec's documented profiles
  refine.py      the three conditions: safety, availability, timing
  synthesis.py   the greatest interface every rail refines
  _p4.py         bridge to HoldSpec
```

## Honest limitations

Timing is whole days — no cut-offs, weekends or holidays. The six archetypes
are **ours**, written from published descriptions; results resting on them
inherit that. The documented six cover one payment method from two providers.
Profiles record capture and validity but not settlement or refund windows, so
those are the archetype's and marked assumed — the Adyen timing violation is
*not* one of those, it turns on the documented 10-day validity. See
`ASSUMPTIONS.md`.

## Licence

MIT. Author: Abhishek Sharma (ORCID 0009-0007-1103-2103).
