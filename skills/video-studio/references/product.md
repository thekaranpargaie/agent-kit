# A real product on screen

Read this before the script when the video shows a real app or site. Never draw a screen from memory: one video showed cards where the real page has a table, and had to be made again.

1. **Open every screen the video will show**, in a browser the user allows, and take a picture of each. Note the layout, the exact labels and buttons, the font, the colours (`getComputedStyle`), and how it looks empty and loading. Ask before you copy icons, fonts or pictures into the project; those are downloads.
2. **Read its code when you have it.** The component and its CSS show the real sizes and words. The settings show what appears when. Keep a copy of what you used in `qa/`.
3. **Show what it really does.** Each action in the video must give the result it gives in the product. If a feature is off or not released, leave it out.
4. **Write down the source.** `reference` in `video-project.json` names the screen or file behind each picture.

Your drawing may be simpler: fewer rows, sample data with the "illustrative" label, larger text. Layout, labels, icons and order stay true.

**Private things.** No real customer names, emails, addresses, amounts or keys, also not in the background. Replace them before you draw.

When the page is built, hold each still beside its picture and look for differences. The user knows this product better than you do and will see the first wrong label.
