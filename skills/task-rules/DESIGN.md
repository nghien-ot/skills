# Design vocabulary

Read when designing an approach, placing seams, or writing or reviewing a spec.

Use these terms when designing an approach, placing seams, and writing a spec, so plans, specs, and reviews mean the same thing.

- **Module:** anything with an interface and an implementation, at any scale (function, class, package, slice).
- **Interface:** everything a caller must know: the types, plus invariants, ordering, error modes, configuration, and performance. Not just the signature.
- **Depth:** behaviour per unit of interface. A **deep** module hides a lot behind a small interface; a **shallow** one's interface is nearly as complex as its implementation.
- **Seam:** the place where behaviour can change without editing that place; where a module's interface lives. Choosing where to put it is its own decision.
- **Adapter:** a concrete thing filling the interface at a seam.
- **Leverage:** what callers gain from depth. **Locality:** what maintainers gain: change and bugs concentrate in one place.

## Principles

- Prefer deep modules: fewer methods, simpler parameters, more complexity hidden.
- **Deletion test:** imagine deleting the module. If complexity vanishes, it was a pass-through; if it reappears across callers, it earns its keep.
- The interface is the test surface: callers and tests cross the same seam. Wanting to test past it means the module has the wrong shape.
- One adapter is a hypothetical seam; two is a real one. Add a seam only where something actually varies.
- For testability: accept dependencies instead of creating them, return results instead of producing side effects, and keep the surface small.
- Prefer existing seams to new ones, and the highest seam possible; the fewer seams in the change, the better.
- When the interface shape is the open question, design it twice or three times, in radically different ways, and compare them on depth, locality, and seam placement.
