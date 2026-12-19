# Illustration review for Bornot2B

Applies to new issues from 08 onward, including replacement images. Review the
actual final files used by the site, at full resolution and in the page.

- Use a consistent five-digit hand model: four fingers and a thumb. Count only
  exposed digits; natural occlusion during a grip is allowed. Use the shared
  [five-digit hand reference](character-hands-five.webp). A fully exposed hand
  must visibly show four long fingers and a separate thumb; a nearby prop is
  not an excuse for a three-long-finger cartoon mitten. Check both hands
  of each character, wrists, limb continuity and left/right consistency.
- Check contact with props, load support, perspective, joints, tool geometry,
  repeated or floating parts, feet, shadows and reflections.
- Documents face their reader. Book titles and author names match the source.
  Avoid invented labels, metrics or interfaces in narrative art.
- Use exactly one small bee per story illustration. Check its wings, antennae
  and silhouette. The logo is separate from the scene.
- Inspect cutout edges on light and dark backgrounds; reject stray pixels,
  opaque halos, accidental clipping and obvious colour fringes.
- Inspect desktop and narrow layouts: the scene must not hide text, collide
  with navigation, become unreadable, or expand the page horizontally.

Record each accepted source image and its SHA-256 in
`docs/image-reviews/issue-NN.json`. The validation step checks the reviewed
bytes and review completion. It does not detect anatomy errors automatically
and does not establish that an illustration is perfect.

JPEG social previews are format conversions without cropping. They are mapped
to their reviewed source artwork in `site/assets/social/images.json`.
