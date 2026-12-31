# A real product on screen

Read this before the script when the video shows a real app or site. Never draw a screen from memory: one video showed cards where the real page has a table, and had to be made again.

1. **Take a true picture of every screen the video will show.**
   ```
   node S/screen.mjs D http://localhost:3000/orders --name home
   node S/screen.mjs D http://localhost:3000/orders --name sent --do "type=#email:asha@example.com; click=Send; wait=800"
   ```
   It works for files and for pages running on this computer, without the user's logins. It prints the place of every button and heading, and the page's colours, fonts and corners: take your `look` from them. Same `--size` for all pictures of one screen; `390x844` for a phone. A press that saves, sends or pays: ask first. `--hide ".customer"` covers private parts.
   Any other page, or one behind a login: ask the user for screenshots, then `--picture their.png --name home --mark "Send=820,410,160,48"`.
   Look at each picture once: finished, nothing half loaded, nothing private.
2. **Read its code when you have it.** The component and its CSS show the real sizes and words. The settings show what appears when. Keep a copy of what you used in `qa/`.
3. **Show what it really does.** Each action in the video must give the result it gives in the product. If a feature is off or not released, leave it out.
4. **Write down the source.** `reference` in `video-project.json` names the screen or file behind each picture.

Show the picture itself (`M.screen`, see [pieces.md](pieces.md)) and move in until it can be read. Draw a part again only when it must change in a way the pictures do not show; then layout, labels, icons and order stay true, and sample data gets the "illustrative" label.

**Private things.** No real customer names, emails, addresses, amounts or keys, also not in the background. Replace them before you draw.

When the page is built, hold each still beside its picture and look for differences. The user knows this product better than you do and will see the first wrong label.
