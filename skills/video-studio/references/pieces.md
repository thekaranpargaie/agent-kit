# Screens, numbers and diagrams

Read this when the picture is a product, a figure or a mechanism. The kit's pieces know place and time. They have no colours and no style: those come from your `look`, or every film gets the same bars and the same browser window.

## A product, shown working

One task, from the first press to the result. Pictures first ([product.md](product.md)), then the code below. `#page`, `#hand` (a pointer you draw, its tip at 0,0) and `#spot` (an empty box) stand inside `#world`. Take every `spot` in the setup, before `M.start`.

```js
const page = M.screen($('#page'), { shot: 'home', w: 1500, peak: 'sent' });
const send = page.spot('Send'), near = page.spot('Send', { pad: 260 }), sent = page.spot('Sent', { of: 'sent', pad: 200 });
const press = M.at('b2', 'send');                                  // the press lands on the word
M.sound('click', press);
// in the frame:
const f = M.focus(t, [[0, null], [1.2, near], [press + 0.6, sent]]);
M.set($('#world'), f);
$('#spot').style.boxShadow = `0 0 0 4000px rgba(0,0,0,${0.45 * f.dim})`;     // darkens all but the box you laid #spot on; leave out when it is clear without
page.show('sent', M.become(t, press + 0.05, 0.3));
const p = M.pointer(t, [{ at: 0, x: 1500, y: 900 }, { at: press, x: send.cx, y: send.cy, press: true }]);
M.set($('#hand'), { x: p.x, y: p.y, s: p.s });
```

- `kind: 'browser'` only when it matters that this is a website; the plain picture is stronger.
- The whole screen is seen once, at the start, for a second. After that, only the part that matters.
- The result begins at `press`. A result that comes late looks broken.
- Leave room for the captions when you choose a box: they cover the lowest fifth. This holds for the first view too: nothing you will press lies there.
- Typing: lay `M.type(t, at, text)` over the field, in the page's own font and size. Name one `key` sound for every second or third letter, not for each.
- The pointer leaves when it has nothing more to do.

## A number

- Ask what it is a share of, from when to when, and from what to what. "Up 40%" alone is not a picture.
- Show the two things it compares, at true size, before the number itself. `M.scale([from, to], px)` starts at zero; a bar that does not is a lie. Place the words clear of the tallest bar at its final size.
- `M.count` lands on the word that says the number, and then stays still for 2 s. Give the box the width of the last value, with `font-variant-numeric: tabular-nums`.
- One number is the hero. Others are labels.
- Sizes work better than charts when there are two values; a line only for four points or more. Label the line at its end, not in a legend.
- Invented sample values carry "illustrative" on screen.

## How something works

- Draw the thing, not boxes with names in them. If only boxes are left, let something travel through them: a letter, a coin, a drop. The viewer follows it to the end.
- One path. Side branches appear only when the voice needs them, then go to 30%.
- A line between two things draws itself (`M.draw`) from cause to effect, on the word that joins them.
- Two things compared: the same drawing twice, the same size and place, with one difference.
- A list in the voice is one picture that gains a part each time, not a card for each item.
- Code: at most eight lines, 44 px or more, all of it there from the start, with the line being talked about at full strength and the rest at 35%.
- A map: only the outline, the places named, and the way between them.
