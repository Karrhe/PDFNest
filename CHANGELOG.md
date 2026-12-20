# Changelog

All notable changes to PDFNest. Issue IDs refer to [`docs/KNOWN_ISSUES.md`](docs/KNOWN_ISSUES.md).

## 0.3.9 — 2026-12-20

### Changed
- Switching back to another open PDF tab shows its pages at once instead of rendering them again: the
  page cache now keeps the rendered pages of every open PDF (like a browser's open tabs), least recently
  used first, within one shared budget raised from 80 to 120 megapixels (at most about 480 MB). Closing
  or re-opening a PDF frees its pages.

## 0.3.8 — 2026-12-18

### Changed
- Settings → Shortcuts says when a recorded shortcut is one macOS keeps for itself (⌘H hides the app, ⌘M
  minimizes, …) and which shortcut PDFNest uses instead.
- On the Mac the find bar's previous/next tooltips list ⌘G and ⇧⌘G, in Mac key symbols.
- README: step-by-step Mac install, including how to let macOS open PDFNest the first time (Open Anyway in
  Privacy & Security, Control-click on Sonoma, or `xattr` in Terminal for "is damaged" messages).

## 0.3.7 — 2026-12-18

### Fixed
- On the Mac, ⌘H hid PDFNest instead of highlighting the selection: ⌘H is macOS's *Hide* shortcut. Mac
  shortcuts that macOS keeps for itself (⌘H, ⌥⌘H, ⌘M, ⌘Q, ⌘, …) are no longer used. *Highlight
  selection* is ⌃⌘H on the Mac, as in Preview, and stays Ctrl+H on Windows. Shortcuts are now kept per
  computer, so one changed on the Mac no longer changes the PC's.
- On the Mac, *find next / previous* also answer ⌘G / ⇧⌘G (F3 is Mission Control there). Tooltips show
  shortcuts the way the OS writes them (⇧⌘S on the Mac).
- With *Fit width* or *Fit height*, the reader sometimes jumped back to the previous page while scrolling.
  A resize of the reader (window, panels) re-fits it 120 ms later, and that re-fit went back to the page
  that was on screen when the resize happened. It now keeps the page on screen when it runs.

### Added
- Diagnostics: when the reader jumps backwards by itself (more than a third of the screen at once), the
  cause is appended to `.local-data/scroll-jumps.log` on that computer (on the Mac:
  `~/Library/Application Support/PDFNest/.local-data/`), with the last inputs before it.

## 0.3.6 — 2026-11-09

### Fixed
- The data folder filled up with cloud-sync conflict copies (`user_config 2.json`, `user_config(1).json`,
  `recentnotes 2.json`, `migration_state(1).json`…). They came from both computers writing the same files:
  - `user_config.json` was rewritten on every window close. It is now written only when a shared
    preference changes, and only the preferences changed on this computer are applied to the file as it
    is, so a stale copy never undoes the other computer's change.
  - `migration_state.json` belongs to one computer; it is now kept beside the data-folder pointer, which
    is never synced. The old file is still read, never written.
  - `library.json` and `recentnotes.json` were rewritten as readable copies after every save. Each
    computer's replica in `*.json.sync/` already holds everything, so the plain files are now only read.
  - Conflict copies named like `name(1).json` were not recognised. Existing copies of every kind are
    merged (library, book list, notes) or moved into `conflicts/` (settings, migration state) on start.
- Obsidian “Links back” did not work on the Mac. A `pdfnest://` link held the PDF path of the computer that
  wrote the note, so a note written on Windows pointed the Mac at `C:\…`. Links now also carry the
  book's id, and opening one finds this computer's copy: by id, else by any computer's recorded path,
  else by a unique file name, so older links work too. Vault note files keep the path they were written
  with instead of flipping between the two computers' paths on every save.
- On macOS the *Links back* setting was a greyed-out checkbox; it now says that links always work there.

## 0.3.5 — 2026-11-09

### Added
- Select several books on Home and in library folders: Ctrl+click (⌘-click on the Mac) adds or removes one,
  Shift+click selects a range, Ctrl+A selects every book shown. Selected books are outlined.
- Act on all selected books at once: *Move to folder* in the right-click menu, dragging them onto a folder
  in the Folders sidebar (the drag picture shows how many), `Delete` / `D` to move them to the Archive,
  *Restore* in the Archive, and *Permanent delete N PDFs…* or `Shift+Delete`, which asks once and names how
  many books it removes (the PDF files and their notes stay on disk). One book works as before.

### Fixed
- Adding the same disk folder on both computers before they synced made its library folders appear twice.
  Folders created by adding a folder now get the same id on every computer, so they merge into one.

## 0.3.4 — 2026-11-08

### Fixed
- Folders made on one computer disappeared after the other computer filed books (“Mac's folder missed after
  I add files in Win”), and books disappeared while their folders stayed (“Win shows folders with no books”).
  Both computers rewrote the same `library.json` / `recentnotes.json`; the cloud kept the last one, and
  PDFNest then took “missing from the other copy” for “deleted there”. Each computer now writes only its own
  replica (`*.json.sync/<computer id>.json`) with a change time per folder, book, note and bookmark and an
  explicit marker for deletions; the newest change per item wins. The plain files are still written as
  readable copies.
- Folders and books kept only in iCloud conflict copies (`library 2.json`, `recentnotes 2.json`) are merged
  back in.
- A save is refused, with a warning, while this computer's own replica is only in the cloud and has not
  downloaded, instead of replacing it.

## 0.3.3 — 2026-11-08

### Added
- Books keep one path per computer: a book added on the PC shows on the Mac with its cover, notes and reading
  position, and is located there once (double-click, *Locate PDF on this computer…*, or adding the file),
  without changing where the PC finds it.
- Adding a folder builds the same folder tree in the library and files each PDF into its subfolder.
- Drag a book onto a folder in the Folders sidebar (a real drag with a picture of the row; the sidebar appears
  while dragging, also from Recent).
- `D` on Home moves the selected book to the Archive, like `Delete`.
- Touchpad pinch zoom on macOS; smooth pinch zoom on Windows precision touchpads.

### Fixed
- Left / Right arrows did not turn pages after clicking in the PDF (the scroll area took them).
- Library folders, filing, renames and the archive (`library.json`) are merged with the other computer's
  changes instead of overwritten; the open window picks up the other computer's books when it is activated.
- Settings → Storage showed the data folder twice and repeated it in every path below; files inside the
  data folder are now shown relative to it.

## 0.3.2 — 2026-11-08

### Added
- Sync between a Windows PC and a Mac through a data folder in iCloud Drive (or OneDrive / Dropbox): choose
  the same cloud folder in Settings → Storage on both. A PDF's notebook is found by its path relative to the
  data folder, then by a content fingerprint, so the same PDF shows the same notes, highlights, bookmarks and
  reading position on both computers (README → *Sync between Windows and Mac*).
- Saving notes, bookmarks and history merges with the copy on disk, so a computer with a stale copy no
  longer overwrites notes or books added on the other one. Sync-client conflict copies (`notes 2.json` etc.)
  are merged and moved to `conflicts/`.
- Evicted iCloud files (`.name.icloud`) are downloaded before they are read, and never overwritten meanwhile.

### Changed
- New PDFs get a key from their path relative to the data folder instead of the absolute path. Existing
  notebooks keep their keys; a one-time migration adds `relpath` and `fingerprint` to their `manifest.json`
  and `rel_path` to history entries.
- Window size, the data folder, export and last-opened folders, the Obsidian vault folder and the
  `pdfnest://` registration are kept per computer in `.local-data/machine_settings.json`.

## 0.3.1 — 2026-11-08

### Added
- Obsidian integration (Settings → Obsidian): one Markdown file per note in your vault plus a generated
  `_Index.md` per book; two-way sync with conflict copies (`*.pdfnest-conflict.md`); deleted notes go to the
  vault's `.trash`; *Open in Obsidian* button.
- `pdfnest://open?path=…&page=…&note=…` links that jump back to the PDF page or excerpt; optional per-user
  link handler registration; PDFNest now runs as a single instance and accepts links or `.pdf` paths on the
  command line.
- Library: add several PDFs at once, add every PDF in a folder (with subfolders), or drag PDFs and folders
  from Explorer onto Home or onto a library folder; the add button is now a menu, and folders' right-click
  menus offer the same.
- Background render worker processes (`PDFNEST_RENDER_WORKERS`, default 2) for slow pages such as scanned books.
- Notes panel **Summary** tab: every highlight and underline, grouped by PDF outline section (by page where
  a page has no section), with its note if it has one; click to jump, double-click to add a note;
  *Export summary* writes `Highlights.md` (into the Obsidian book folder when a vault is set).
- **Notes** button in the document bar shows or hides the notes panel, like **Contents**.
- macOS app: `scripts/build_macos_app.sh` builds `PDFNest.app` (`.icns` icon, `pdfnest://` URL scheme and
  `.pdf` document type in `Info.plist`, ad-hoc signed) and packs it as `PDFNest-<version>-macos-<arch>.dmg`;
  `.github/workflows/release.yml` builds Windows x64 and macOS arm64 and x86_64 on tag pushes or manual runs
  and attaches the Windows `.zip`/`.exe` and macOS `.dmg` files to the GitHub Release.
- `scripts/build_windows_exe.ps1` takes `-Python`, and falls back to `PDFNest-Icon.png` (generating the `.ico`)
  when the untracked `release_assets/` folder is missing, so it runs on a fresh checkout.
- macOS: PDFs opened from Finder and clicked `pdfnest://` links (delivered as `QFileOpenEvent`, not on the
  command line) open in PDFNest.

### Changed (macOS)
- The frozen macOS app stores its data in `~/Library/Application Support/PDFNest/` instead of beside the
  executable inside the read-only, signed app bundle. Windows builds and source checkouts are unchanged.
- Settings → Obsidian → *Links back* is disabled outside Windows (the app bundle declares the scheme).

### Changed (notes)
- Highlights and underlines no longer create a note automatically. A note is optional and each highlight or
  underline has at most one: right-click it (or its Summary row) → *Add note* / *Open note* / *Delete note*.
  Deleting the note keeps the marked text; *Delete highlight* removes both. Existing highlights whose note
  holds only the generated title and quote count as having no note (the text is kept and reused if a note is
  added later); these no longer get files in an Obsidian vault.

### Changed
- Pages render at the screen's device pixel ratio instead of a fixed 2x.
- Only on-screen pages render immediately; buffered pages fill in afterwards and keep appearing during
  continuous scrolling (throttled instead of debounced); page widgets are reused while the zoom is unchanged.
- The empty "Other" settings page is replaced by "Obsidian".
- Open / Add / Relocate PDF use the system file dialog instead of Qt's own, and start in the last-used folder.

### Fixed
- Adding a PDF that was already in the library reset its last-read page to 1.
- `scripts/build_windows_exe.ps1` silently built nothing when the venv's `pyinstaller.exe` launcher was stale
  (after moving the project); it now runs `python -m PyInstaller` and stops on failure.

## 0.3.0 — 2026-10

### Added
- Find in PDF: `Ctrl+F` find bar, `F3`/`Shift+F3`, match case, whole words, highlighted matches, incremental search.
- Note search: sidebar note filter; Home search matches note content with match counts.
- Password prompt for encrypted PDFs.
- Contents ⋯ → *Restore original PDF*; `.pdfnest.bak` backup before the first contents save.
- Settings → Storage → *Back up all data...* (verified `.zip`).
- LaTeX renderer (`latex.py`): nested fractions, roots with index, binomials, accents, `\mathbb`/`\mathcal`/`\mathfrak`,
  fonts, `\left…\right`, matrix/cases/aligned/array environments, display-math limits, 228 symbols, 36 functions.
- Markdown: strikethrough, task lists, footnotes, definition lists, abbreviations, 2-space nested lists, `~~~` fences.
- `docs/markdown-compat.md`, `docs/KNOWN_ISSUES.md`, `docs/audit/*`, `scripts/bench_render.py`, `scripts/gen_markdown_compat.py`.

### Fixed
- Saving contents corrupted PDFs with bytes before `%PDF-`; follow-up saves failed (I-01, I-02).
- Signed / restricted / XFA PDFs could be rewritten (I-04); invalid contents reached MuPDF (I-05).
- Corrupt notes, index, history, settings or library files: crashes, silent resets, overwritten notes (I-06 – I-08).
- Note saves reset the manifest page count and last-read page (I-09); non-atomic writes (I-10).
- Encrypted PDFs crashed on open (I-11); selection and highlights misplaced on rotated pages (I-12).
- Repeated rasterization while scrolling (I-13); huge pages (I-14); broken pages (I-15); unclear open errors (I-16).
- O(notes × outline) chapter lookups (I-17).
- Stacked fractions, `$` amounts, missing LaTeX and Markdown features in the preview (I-18 – I-22).
- Migration dropped or crashed on bad legacy files (I-25); a missing data folder showed an empty library (I-26);
  unhandled export errors (I-27).

### Changed
- `main.py` split into `ui/`, `pdf/`, `services/` modules (compatibility re-exports kept).
- Test suite moved to pytest and split by area; 276 tests (was 64).
- `__version__` now matches the package version.

## 0.2.5 and earlier

See the git history (`Release PDFNest 0.2.x` commits).
