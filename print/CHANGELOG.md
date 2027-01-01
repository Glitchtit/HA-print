## 0.1.40

- Shopping list prints (integration 0.1.17): the groups Vihannekset, Voi, Leivonta, Jälkiruoat, Nenäliina, Ravintolisät and Kodin tarvikkeet print in their aisle instead of last, Kasvisjuomat prints with the milk, and clothes and tobacco no longer print under Juomat

## 0.1.39

- Recipes: a one-part prep note with a short real word, such as "iso sipuli" for onion, is printed again; only amounts and units like "2 dl" or "200 g" next to the product name still make a note count as a duplicate

## 0.1.38

- Recipes: a one-part prep note such as "vuoan voiteluun" for butter or "kuorittu ja raastettu porkkana" for carrot is printed again; only a note that is just the product plus an amount, like "kerma 2 dl", is dropped

## 0.1.37

- Recipes: a recipe slip keeps prep notes such as "vuoan voiteluun" for butter instead of dropping them because they mention the product

## 0.1.36

- Recipes: the QR code opens the recipe's own link again when it has letters like œ or Š; only the printed link under it uses oe or S

## 0.1.35

- Printing: œ, ł, đ, ı, ẞ and the fractions ⅓ ⅔ ⅛ ⅜ ⅝ ⅞ print as oe, l, d, i, SS and 1/3 etc. instead of ?

## 0.1.34

- Printing: letters the printer lacks, such as Š or ř, print as S or r instead of ?
- Label designer: a long link or Wi-Fi key in a text box breaks onto the next line instead of running off the label
- Pull requests now run the add-on, integration and designer tests, not only the image build

## 0.1.33

- Integration 0.1.16: while Storage or Print restarts, Home Assistant shows "HTTP 502 Bad Gateway" instead of a raw nginx HTML page
- Integration 0.1.16: an automation printing an empty shopping list (or one where every item is done and done items are skipped) gets an error instead of a blank slip
- README: to-taste ingredients print as "Suola (to taste)"

## 0.1.32

- Integration 0.1.15: a Storage or Recipes refusal (such as a missing list or recipe) shows the add-on's own reason instead of a bare HTTP status line
- Label designer: saving under a name a template already has asks whether to replace it instead of adding a second template with the same name
- Label designer: a photo wider than the 576 px receipt is shrunk to 576 px before it is stored, so a phone photo no longer stores megabytes per block
- SVG prints: a plain-ASCII file that declares US-ASCII, ISO-8859-x or windows-125x prints instead of being refused; any non-ASCII byte under a non-UTF-8 declaration is still refused
- Label designer build tools (vite, postcss, nanoid) updated to versions with published security fixes; nothing that ships in the add-on changed

## 0.1.31

- Label designer fits a phone screen instead of scrolling sideways
- Label designer: a quick double tap on Save no longer saves the design twice
- Printing an SVG no longer makes other prints and the status page wait
- SVG prints: a file not saved as UTF-8 (such as UTF-16) is refused, so the entity check cannot be bypassed by re-encoding

## 0.1.30

- Label designer: Save after a visit to the SVG tab updates the loaded label instead of adding a second one with the same name
- Label designer: "Load failed." no longer stays on screen after a later load works; load and delete errors show the server's reason
- SVG prints: a file with an ordinary `<!DOCTYPE svg PUBLIC ...>` line (Wikimedia, older Illustrator) is accepted; a DOCTYPE with an internal subset or any `<!ENTITY` is still refused
- Recipe prints leave out the Ingredients or Steps heading when the recipe has none
- README: `beep_duration_ms` is 50–450 ms (longer values beep 450 ms)

## 0.1.29

- A print or status check aimed at a switched-off printer no longer freezes the add-on's other requests while it waits; prints now go to the printer one at a time
- Recipe text with a lone `<` or `>` (such as "cook <10 min, drain -> serve") prints in full instead of losing everything between the two

## 0.1.28

- Label designer: saving a loaded template under its own name updates it instead of adding a second copy (loading fills in the name; a different name still saves a new template)
- Label designer: deleting a template and loading one over an unsaved design ask first
- Recipe prints keep a note's preparation when the note also names the product (short names such as Voi), instead of dropping the whole note
- Long recipe and shopping-list titles wrap at word breaks

## 0.1.27

- The lightest print density (`print_density: 0`) is used as set, instead of being printed as 5
- The `full_width_px` option now sets the width of designer and SVG prints (it was ignored, so they always came out 576 dots wide; set 384 for a 58 mm printer)

## 0.1.26

- The print API now also answers on its IPv6 address, so Stock and Recipes stop logging "connect() failed (111: Connection refused)" for calls to it (they were already working over IPv4)

## 0.1.25

- Security: axios updated in the app (lockfile only): axios 1.17.0 → 1.22.0, form-data 4.0.5 → 4.0.6, follow-redirects 1.16.0 → 1.16.3, which clears the advisories `npm audit` reported

## 0.1.24

- Label designer: a text block whose lines run past the bottom of its box prints in full (the preview grows to show it too), instead of being cut off at the box's edge

## 0.1.23

- A switched-off or unreachable printer is reported as "Printer not reachable at <host>:<port>: Connection refused" (HTTP 503), so HA-stock's toast and the `ha_print` actions say what is wrong instead of "status code 500"

## 0.1.22

- Dashes, curly quotes, "…", "•" and thin spaces print as their plain counterparts (-, ', ", ..., *) instead of "?": HA-stock's "Shopping list — K-Citymarket" and recipes copied from the web come out readable

## 0.1.21

- Receipts are printed in English: "Shopping list", "Servings", "Ingredients", "Steps", "(to taste)" and "(empty list)". Product names and aisle names stay in Finnish

## 0.1.20

- New icon and logo in the add-on store, part of one matching set across all GlitchyRee apps
- Integration 0.1.4: its own icon and logo on the Integrations page (Home Assistant 2026.3 or newer)

## 0.1.19

- Integration 0.1.3: `ha_print.shopping_list` prints the product to buy for a generic item ("Pirkka creme fraiche 18% 150g" instead of "Crème fraîche"), in that product's aisle

## 0.1.18

- Shopping lists print each row's quantity the way Storage shows it, units included ("3,5 dl Kerma" instead of "3.5 Kerma"); requests may send `qty_text`, which wins over `amount` + `unit`
- A to-taste recipe ingredient prints "Suola (maun mukaan)" instead of "0 rs Suola"
- Integration 0.1.2: `ha_print.shopping_list` sends each row's unit and quantity text from Storage, prints free-text notes as the item (like HA-stock), and sorts aisles with HA-stock's full list (116 keywords, previously 32, so far fewer items land in "Muut"); `ha_print.recipe` prints the recipe again instead of an empty one titled "Recipe"

## 0.1.17

- Integration 0.1.1: no more "Detected blocking call to load_verify_locations" warnings at Home Assistant startup. HTTP clients now reuse Home Assistant's pre-built SSL context instead of loading the certificate bundle inside the event loop

## 0.1.16
- **Fix: ingredient amounts missing on recipes printed from HA-recipes.** Quantities sent as `amount_needed` / `unit_abbrev` (the HA-recipes 🖨 button) were dropped because the request model materialised an empty `amount` / `unit` alongside them and the renderer preferred the empty one. Amounts now print again (e.g. `- 5 dl maito`). The `ha_print.recipe` service path was unaffected.

## 0.1.15
- **QR code on printed recipes.** A recipe receipt now ends with a QR code pointing at the recipe's original web page, with the URL printed underneath as a fallback. Recipes without an http(s) source (e.g. a cookbook reference) print as before.

## 0.1.14
- **Smooth downward dragging.** Dragging a block down now expands the canvas continuously under the cursor instead of catching on the old canvas edge (which forced repeated release-and-redrag). Blocks are still kept within the paper width and above the top.

## 0.1.13
- **Blank feed now extends the print.** A blank-feed block below your content now pushes the cut line (and the actual cut) down to include the trailing space, instead of being ignored because it has no ink. Other blocks still trim to their printed pixels.

## 0.1.12
- **Drill guide crosshairs get a circle.** Each crosshair now has a small circle around it (touching the arm tips), making a clearer center-punch target.

## 0.1.11
- **Vertical print calibration (`print_scale_v`).** Thermal printers' paper feed varies slightly from their nominal dpi, so a drill guide can print a hair short (e.g. 300mm measuring ~297mm). New option vertically scales the printed bitmap to correct it: set `print_scale_v` to intended ÷ measured (e.g. 300/297 ≈ 1.010). Default 1.0 (no change). Applies to the designer and SVG prints.

## 0.1.10
- **Canvas auto-fits the content.** The designer canvas now grows and shrinks to fit the blocks (live, while you drag) instead of being a fixed length. The ± buttons are now a trailing-space offset on top of the auto-fit, shown in red next to them.

## 0.1.9
- **Drill guide block.** A new designer block that prints two crosshairs joined by a vertical line, a precise center-to-center distance apart — a drilling/mounting template. Set the spacing in millimeters in the properties panel; it prints at true scale (assumes a 203 dpi printer). Its length follows the distance, so resizing is disabled; just drag to position.

## 0.1.8
- **Printer sidebar icon.** The Home Assistant sidebar entry now shows a printer icon (`mdi:printer`) instead of the default puzzle piece.

## 0.1.7
- **Much less blank paper before the cut.** The driver was feeding ~35mm before every cut: it called both a manual 6-line feed *and* python-escpos's `cut()`, which feeds 6 more lines by default. Now it uses the printer's "feed to cutter and partial-cut" command (`GS V B`), which advances the paper only as far as the cutter needs. New `cut_feed_lines` option (0–20, default 0) adds extra trailing margin if you want it.
- **Accurate cut line in the designer.** The print and the on-canvas cut line are now trimmed to the last actually-printed pixel instead of to the blocks' bounding boxes, so an oversized box around a QR/barcode or a tall/empty block no longer leaves a gap before the cut.

## 0.1.6
- **Delete key removes the selected block.** Click a block in the designer and press Delete (or Backspace) to remove it. Ignored while typing in a text field.

## 0.1.5
- **Receipt designer (new ingress web UI).** The add-on now ships a real web UI (not just the health page). A free 2D drag-and-drop canvas at 80mm proportions (576px printable width) lets you place styled text/headings, uploaded PNG/JPG images, dividers/blank feed, and QR codes & barcodes, then print the composed layout. The browser rasterizes the canvas to a bitmap, so what you see is what prints.
- **Alignment snapping.** Dragging a block snaps it to the canvas center lines and to nearby blocks' edges/centers, with on-canvas guidelines. The canvas redraws live while dragging. Hold Ctrl (or ⌘) to bypass snapping for free placement.
- **Save & reuse designs.** Layouts can be saved as named templates (stored in the add-on's `/data`) and re-loaded/re-printed later.
- **Direct SVG printing.** A separate tab accepts an uploaded `.svg`, rasterizes it server-side via librsvg to 576px-wide, and prints it. Design to 576px wide (72mm @ 203dpi), any height, pure black on white, convert text to paths.
- **New print endpoints:** `POST /api/print/image` (base64 PNG) and `POST /api/print/svg` (base64 SVG), plus templates CRUD under `/api/templates`.
- **Crisp QR/barcodes.** Line-art (designer composites, SVG) prints with a hard threshold by default instead of Floyd-Steinberg dithering, which keeps QR finder patterns and barcode bars scannable. Photographic content can still opt into dithering. The recipe hero image is unchanged (still dithered).
- New options: `full_width_px` (default `576`) and `svg_default_dither` (default `false`).

## 0.1.4
- **Beep after print** — new options to make the printer chirp when a receipt finishes:
  - `beep_after_print` (default `false`)
  - `beep_count` (1–9, default `2`)
  - `beep_duration_ms` (default `200`)
- **Print density** — `print_density` (0–8, default `5`, matching the XP-80T factory setting). Sent via `GS | n` at connect time. Bump up for more contrast on faded paper, down to save thermal head life.
- **Custom header / footer text** — `header_text` and `footer_text` options. Printed centered in `note_style` above the title and below the cut respectively. Empty by default. Useful for a household name or a "tervetuloa kauppaan" tagline.

## 0.1.3
- Driven by the XP-80T selftest, which revealed the printer can do **48 chars/line at Font A** (we'd been assuming 32) and that it ships with **Chinese character mode enabled** (which is why å/ä/ö rendered as CJK glyphs):
  - Default `column_width` raised to **48** (matches Font A at the printer's actual 576-dot width).
  - Driver now sends **`FS .`** (cancel Kanji mode) at connect time so the selected codepage (CP858 by default) is actually honored. Should fix the garbled Finnish/Swedish chars.

## 0.1.2
- **Granular font sizes per section.** Four new add-on options let you tune each region independently:
  - `title_style` (default `a1x2-bold` — Font A, double height, bold): the "Ostoslista" / recipe name banner.
  - `header_style` (default `a-bold-underline` — Font A, bold, underlined): aisle labels and "Ainekset"/"Ohjeet".
  - `item_style` (default `b` — Font B, smaller): list items, ingredients, instructions.
  - `note_style` (default `b`): per-item notes and the recipe source URL.
- Style spec syntax: `<font>[<WxH>|<scale>]-<modifier>...`. Examples: `a`, `b`, `a2` (Font A 2x both dims), `a1x2` (tall not wide), `a2x1` (wide not tall), `b-bold`, `a-bold-underline`, `a3-bold` (3x scale via `custom_size`).
- `printer_profile` and `column_width` explainer in README.

## 0.1.1
- Fix layout on XP-80T (and any printer running the python-escpos `default` profile at 384 dot width):
  - Default `column_width` lowered to **32** (matches Font A at default profile).
  - Compact item prefix: `[ ] 1 Banaani` instead of `[ ] 1       Banaani` — no more chasm between amount and name.
  - Long names word-wrap in Python with indented continuation lines instead of getting truncated and mid-word-wrapped by the printer.
  - Dropped the `…` ellipsis (not in CP858; was printing as `?` on the receipt).
- **Recipes**:
  - Body text now uses **Font B** (smaller, ~33% denser) — a recipe fits on far less paper.
  - Title drops `double_width` (keeps `double_height` + bold) — no wasted horizontal space.
  - Skip ingredient notes that duplicate the product name. HA-recipes commonly stores the original ingredient text in `note` AND in `product_name`, which made every ingredient print twice.
  - Same compact prefix + word-wrap treatment as shopping list.

## 0.1.0
- Initial release. Stateless HTTP service that renders + prints to an IP-connected 80mm ESC/POS thermal printer (Xprinter XP-80T compatible).
- Endpoints: `GET /api/health`, `POST /api/print/shopping-list`, `POST /api/print/recipe`.
- Forces `CP858` codepage for correct å/ä/ö rendering; partial cut with 6-line feed.
- Sibling-accessible on port `8100` for HA-stock / HA-recipes / HA service-call integrations.
