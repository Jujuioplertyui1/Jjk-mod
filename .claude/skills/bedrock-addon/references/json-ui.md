# Menus and HUD with own art (JSON UI)

Mojang is replacing JSON UI with Ore UI. It works in 26.60 and may stop in a later version. So every menu has to stay usable as a plain
list of buttons, and every HUD line as plain text.

## The hook for forms
A script opens an ordinary `ActionFormData`. The title starts with a mark nobody would type (`§g§s`) and a page letter. The resource pack
replaces the factory of the form screen and shows its own board when it sees the mark:

```json
{ "namespace": "server_form",
  "main_screen_content": { "type": "panel", "size": ["100%", "100%"], "controls": [
    { "server_form_factory": { "type": "factory", "control_ids": {
      "long_form": "@my_book.host", "custom_form": "@server_form.custom_form" } } } ] } }
```

`host` holds the ordinary form (`@server_form.long_form`, hidden when the mark is there) and the own board (hidden when it is not). Other
add-ons' forms keep working that way.

- "Contains" is written as a subtraction: `(not ((#title_text - '§g§s') = #title_text))`.
- Buttons come from the collection `form_buttons`. Give every control a fixed `collection_index` instead of a grid: then every page can be laid
  out freely. The script must send exactly as many buttons as the page has places. Throw an error when it does not.
- Words and pictures per button: `#form_button_text`, `#form_button_texture` and `#form_button_texture_file_system`.
- State (owned, locked, chosen, affordable) goes into the **picture name** or the first letters of the text, not into more layout.
- List every own file in `ui/_ui_defs.json`.

## The HUD
One action bar message carries everything, sent again every second (it fades after 3). The first letters are codes, each one a `§` pair, so that
even without the layout hardly anything of them is visible.

- Put all tests into the **outermost** element, as `$variables`. Inner parts only use `"visible": "$has_it"` and `"texture": "$picture"`.
- Pick a picture from many with a `variables` list of `{ "requires": "…", "$picture": "…" }`.
- Use `visible`, not `ignored`, for tests on text that comes from the game.
- Draw bars as finished pictures (`hex_00` to `hex_20`). That is easier and safer than clipping.

## Space on a phone
Sizes in interface pixels: iPhone about 454 to 506 × 210 to 262, iPad 341 × 256, desktop 427 × 240, the smallest 320 × 210. A board of 380 × 198
fits all but the smallest. Buttons for thumbs: 20 high at least.

The game itself uses: top left for coordinates and chat, top middle for boss bars, right edge from y 50 for effect icons, bottom for hotbar and
touch buttons. The top right corner down to y 50 is free.

## Making it look good
- Draw the board at the size it is shown, two picture pixels per interface pixel, and use nearest scaling.
- One material per meaning: wood for navigation, paper for text, red for spending, steel for admin. One light from above.
- Five sizes of text at most. Dark ink on paper, cream on wood. Check the open tab: pale words on a pale tab were the first fault found here.
- Hover and press are own states: a bright rim, and one pixel down.
- A skill tree reads best as a **place**. Shops in a street: shut, half open with a price tag, lit. No lines between round icons.
- Cards with a real picture of the move beat icons. Render them from the actual models.

## Check it without the game
`graveshift/dev/preview/jsonui.py` reads the real files, lays them out, draws them, and reports every text that is too long. Play the book in
the simulator, save every form, and draw all of them at 468×216, 341×256, 427×240 and 320×210. Properties it does not know are errors, which
also finds typing mistakes that the game would swallow in silence.
