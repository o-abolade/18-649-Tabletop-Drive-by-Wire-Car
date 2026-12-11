# PCB Final Checkoff: Failure Analysis

## Summary

The PCB did not work at final checkoff, and the team had to fall back to a breadboard implementation. Three issues contributed: a design error in the reverse polarity protection circuit, a likely soldering short between the protected 12V line and ground, and a late battery pack delivery. Each is described below with its root cause and what we would do differently.

---

## 1. Reverse Polarity Protection Circuit Design Error

**What happened:** The reverse polarity protection circuit was designed incorrectly in two ways:

- The load was tied to the PMOS **drain** instead of the **source**.
- The zener diode was placed on the **battery side** rather than the **load side**.

When the board was powered on, the DC source could only reach between 4 and 5 volts. We attributed this to the design error.

**Root cause:** A design-time mistake that was not caught before fabrication.

**Lesson learned:** With more time, team members could have independently checked each other's work (design review) and caught the error before the board was made.

---

## 2. Short Between the 12V Protected Line and Ground

**What happened:** To work around issue 1, we removed the MOSFET and directly tied the drain and source together on the board. Testing afterward showed a connection between the 12V input terminal and ground, indicating a short somewhere on the line. The short was most likely created during soldering, and it may also have contributed to the low voltage observed originally.

**Root cause:** Probable soldering defect, possibly aggravated by the rework.

**Lesson learned:** In retrospect, having the board (or more of it) pre-fabricated and professionally assembled would have reduced the risk of assembly-related shorts.

---

## 3. Battery Pack Delivery Delay

**What happened:** The battery pack did not arrive on time, so the board could not have been powered up with its intended power source regardless of the other issues.

**Root cause:** Supplier lead times were not checked in advance.

**Lesson learned:** For projects with tight deadlines, verify supplier lead times before ordering and plan procurement early.

---

## Key Takeaways

| Issue | Root Cause | Corrective Action |
|-------|-----------|-------------------|
| Reverse polarity circuit | Design error (load on drain, zener on battery side) | Peer design review before fabrication |
| 12V-to-ground short | Likely soldering defect | Pre-fabricated / professionally assembled boards |
| Late battery pack | Lead time not checked | Check supplier lead times early |
