# White Rim — Game Design Document

**Core loop**. Orient on the floating island, read two signals, plan a route, observe a response, recover from mistakes and try a faster or cleaner run. In the longer campaign, decide whom to support when the signal network fails.

| Mode | Core interaction | Current evidence |
| --- | --- | --- |
| Development sandbox | Observe scene, camera, object placement and timing | Native script harness |
| Floating Arena | Fly to two gates in order, win or fail, reset | Native AngelScript fixture |
| Third-person action and stealth | Advance with Nila, choose routes and interpret the guard's clues | Design and offline experiments |
| Side-view beat ’em up and hack & slash | Maneuver by lanes and angle, manage readability and stamina | Mode contracts and combat fixtures |
| Isometric tactical | Select units and confirm orders | Selection, assignment and route fixtures |
| Strategic | Allocate wind capacity and choose faction priorities | Resource and narrative fixtures |

White Rim v0.1 is a fly-camera drill on a novel island. A playable original humanoid, movesets, campaign and UI profiles enter the native game after their respective slice gates. Keep each play mode's goals, inputs and conditions in [the profile registry](game-modes/profiles.json).

Design success means a user locates both beacons, understands risk at the rim and recovers after a mistake. Measure completion, time to first gate and wrong-gate attempts using independent runs. Audio and visual cues communicate progression without color alone.
