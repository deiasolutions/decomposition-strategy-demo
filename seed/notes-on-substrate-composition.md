# Notes on substrate composition

A substrate, in the sense used here, is a small set of primitives that other systems can be built on top of. The point of a substrate is not that it does much by itself; the point is that it is composable. Things built on it inherit its guarantees. Things built next to it can talk to things built before it. The substrate's value is the ratio of what's expressible on top to what's specified inside.

This document is a short essay on substrate composition for use as a fixed seed input. Three sections, deliberately structured to give different decomposition strategies different boundaries to find: hierarchy for a structural pass, vocabulary shifts for a density pass, raw token counts for a mechanical pass. The content is honest technical prose — not contrived to demonstrate any single strategy, just long enough that the strategies disagree.

## What a substrate is

A substrate has a small surface and a clear cleavage from what runs on it. Operating systems are substrates: programs run on them, and the OS does not need to know what the programs are about. Compilers are substrates: source languages compile to their intermediate representations, and the compiler does not need to know what the source language was used for. Browsers are substrates: web applications execute through them, and the browser does not interpret the application's domain.

A substrate is opinion-free at the value level. It commits to mechanisms — how memory is laid out, how processes communicate, how function calls return — and leaves values to the layer above. The OS knows there are processes; it does not know what tasks they perform. The compiler knows there are types; it does not know what those types model. The browser knows there are documents; it does not know what those documents say. This is not laziness. It is the discipline that makes composition tractable. If the substrate took positions on values, every program built on it would inherit those positions, and the substrate would no longer be a substrate; it would be an application masquerading as one.

Substrates are characterized by what they refuse to do. The kernel that does not parse arguments. The intermediate representation that does not optimize beyond what its analyses license. The protocol that does not assume what its messages mean. The smaller the substrate's commitments, the larger the space of compositions it permits.

## What composition looks like

Composition over a substrate happens at the boundary the substrate defines. Programs talk to each other through the substrate's primitives — system calls, IR edges, message channels — and not through ad hoc inter-program agreements. The substrate is the lingua franca; programs that want to interoperate target the substrate, not each other.

This has practical consequences. Two programs written years apart by people who never met can compose at runtime if both target the same substrate. They do not need to share a build system, a runtime, a deployment process, or even an authoring language. They share the substrate's primitives, and the primitives carry enough of the contract that interoperation works without further negotiation.

Substrate composition is also what makes runtime extension safe. A new program added to a running system inherits the substrate's invariants automatically. Memory protections still apply. Type checks still hold. Message delivery still terminates. The new program does not have to opt into these guarantees; it gets them for free, because it is hosted by the substrate.

The composition story breaks when the substrate's invariants are broken. A new program that bypasses the substrate's primitives — that talks to the hardware directly, generates code outside the IR, sends messages without using the protocol — is no longer composable. It might work, and might even work well, but it is not on the substrate; it is on the substrate's side, racing it. The cost is paid by everything else trying to compose with it.

## Why the substrate-vs-program distinction matters

The distinction is not always sharp. Operating systems include shells; the shells are programs that run on the OS, but they ship with the OS, and most users would call them part of the OS. Compilers include standard libraries; the libraries are written in the source language and compiled like any other source code, but they are bundled with the compiler. The line between substrate and program is institutional as much as technical — what gets versioned together, what gets shipped together, what gets called when one says "the system."

But the technical line is real. A program can be removed without breaking the substrate; a substrate cannot be removed without breaking the programs. A program can be replaced; a substrate's replacement is the project's most disruptive event. A program can fail without taking the substrate down; a substrate's failure cascades. The asymmetry is what makes the distinction operational, even when the deliverable bundles both together.

This asymmetry shapes the design space. A feature added to a substrate is a permanent commitment; it cannot be removed without breaking everything that came to depend on it. A feature added to a program is a local commitment; the program owns it and can revise. So substrate authors push features into programs whenever they can. The substrate ends up small, opinionated only about mechanisms, and stable across long timescales. The programs end up rich, opinionated about values, and free to change.

## Closing observation

A substrate that lets its programs author more programs is doing something interesting. The asymmetry between substrate and program has not gone away; the substrate still hosts, the programs still run on it. But the loop has closed: the output of one program becomes the input of another, mediated by the substrate, without intervention. This is not new in computing — operating systems have done this since the beginning, with shells and pipelines and process forks — but it is worth surfacing as a property when designing a substrate for new kinds of programs. If the substrate's primitives can carry the work product of a program back into the substrate as the intention of another program, the substrate has become reflexive. It can host its own outputs.

This is the property the demo containing this seed input is designed to witness. The seed is being read by a meta-program, decomposed by three strategies into chunks, and the chunk boundaries are being compared. The work happens inside a substrate that observes its own composition. Whether the strategies disagree is incidental; they will. What matters is that the substrate hosts the act of comparison without distinguishing it from any other dispatch.
