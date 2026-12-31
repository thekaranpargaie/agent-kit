# Soft light: the look to use

Read this when you start the page. Use this look unless the user's own brand is flat, or they ask for something else. Shapes stay simple; light, depth and a little paper make them rich. Their colours replace ours, the rest stays.

## Order, from back to front

1. **Background**: a gradient of three colours, never one flat colour. It changes with the story.
2. **Glow**: one light source. A small strong glow around it, and a very wide faint one (`mix-blend-mode: screen`) that touches half the frame.
3. **Far shapes**: the same shape family as the main ones, paler, closer to the background's colour. Three to five layers in all.
4. **Haze** between the layers: a wide soft band in the light's colour, 0 to 55 to 0% opacity from top to bottom.
5. **The main thing**, the sharpest and most saturated on the frame.
6. **Near shapes**: dark, simple, cut by the edge of the frame. They give scale: grass, leaves, a table edge, a hand.
7. `M.paper(picture)`: darker edges and paper grain over the picture, under the words.
8. **Words.**

Indoors it is the same: wall, lamp or window, shelf out of focus, haze, the thing on the table, table edge.

## Values, for a 1080 px short side

| | |
|---|---|
| Every filled shape | a gradient of two colours: lighter where the light comes from, darker and cooler away from it |
| A round or lit thing | radial gradient, centre at 42% 40%, from nearly white in its colour to its full colour |
| Glow | radius 4 times the light at 75% fading to 0; the wide one 9 times at 55%, 20%, 0 |
| Shadow on the ground | the shape's foot, stretched away from the light, black at 28%, never a blurred box |
| Soft far things (clouds, lights, shelves) | blur of 7 px, 10 to 30% opacity |
| A beam | a narrow polygon, `screen`, 0% at the source, 26% after a fifth, 4% at the end |
| Headline | serif, bold, 138 px, letter spacing -3 px, `text-shadow: 0 4px 40px` of the darkest colour at 40% |
| Captions | sans, 600, 70 px wide or 48 px tall format, on a fade to the darkest colour, not on a solid strip |

Fonts that are already on the computer: `Georgia, "Times New Roman", serif` with `"Segoe UI", "Helvetica Neue", Arial, sans-serif`. Any other font is a download: ask.

## Movement

Small things in the back never stop: haze or clouds drift 5 px a second, leaves bend by a few pixels with `Math.sin(t)`. The main thing moves on the word. Light changes before shapes do.

## Never

- `screen` or `overlay` on something whose colour matters. It turned red, green and blue light white, while the voice said "all the colours".
- A glow behind white words. Move the light away from them.
- More than one light source, or shadows that fall two ways.
- Glass, shiny 3D or outlines around everything. The richness is in the light.
