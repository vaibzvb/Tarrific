# Vehicle artwork

Generated with the built-in image generation tool using the user’s supplied pearl-white exploded coupe as the edit reference. The source is preserved at `docs/reference/car-reference.png`. No Tesla vehicle image or logo was copied into the application. Tesla.com informed the interface’s composition, navigation and restraint.

## Saved prompt set

1. **Body plate — chassis.png.** Preserve the reference camera, wide canvas, car position, pearl-white body and warm-left/cool-right navy studio. Remove floating canopy, detached wheels, battery, guide lines and sparkle; inpaint the exposed chassis/floor. A targeted follow-up removed mistakenly reconstructed mounted wheels, leaving rotors, suspension and wheel wells. Keep the door and wing geometry.
2. **Transparent component atlas — parts.png.** Keep only the floating canopy, both detached visible wheel assemblies, and battery tray on a transparent landscape canvas. Preserve their reference materials, perspective and orientation; remove body, floor, guide lines and marks. The generated atlas drifted in position, so each part is registered independently by transforms in CarScene rather than assuming pixel alignment.
3. **Assembled pose — closed.png.** Reassemble the same coupe: canopy on roof, wheels in arches, battery beneath floor and closed door. Preserve camera, framing, body proportions, navy floor and lighting. Reconstruct hidden geometry; no exploded guides or text.

These three project-bound PNGs are bundled locally. CSS/SVG masks select atlas regions, animate the registered parts, and separate door/wing details. A closed-pose plate supplies coherent hidden surfaces near the assembled endpoint. Intermediate movement is actual component translation, with a short endpoint blend; this is 2.5D artwork, not a mechanically exact 3D model.

Four image-generation calls were used, including the body-plate correction. No separate CLI/image API key was used. Original generated outputs remain in the tool’s generated-images folder; the app references only copies inside this repository.

Desktop proof images are stored under `docs/screenshots/`. Fonts are locally bundled Inter, licensed under the accompanying OFL text.
