# Billcraft guide

How to use Billcraft, step by step, with pictures: https://teejoram.github.io/billcraft-guide/

The shop, people and numbers in the pictures are made up.

| File | What it is |
| --- | --- |
| `index.html` | The start page: new customer or old customer? |
| `new.html`, `new-01-…` to `new-16-…` | New customer: the 16 steps, one page each |
| `old.html`, `old-…` | Old customer: a list with a search box, and one page for each work |
| `style.css`, `images/` | The look and the pictures |
| `theme.js` | The light and dark button |
| `fonts/` | IBM Plex Sans, the app's font, unchanged from IBM's `@ibm/plex-sans` 2.0.0 (SIL Open Font License, `fonts/OFL.txt`) |
| `project/` | Not part of the guide: BillCraft's design screens (`design/`) and pull request review pictures (`changes/<change-id>/`) |

## Add or change something

1. Copy the page that is most like the one you need, and give it a short name, such as `old-bill-cash.html`.
2. Say who can do the work on the line under the title. Name every button as the app shows it. One short sentence for each step.
3. Put what can go wrong at the end, in the `wrong` part, with the message as the app shows it.
4. Add the page to its group in `old.html`. Write `Manager` or `Owner` after the name if a cashier cannot do it. `data-find` holds more words for the search box. Then add it to the side menu (`aside`) of every page in the group, and change the Next button of the page before it.
5. For a New customer page, change the Back and Next links beside it, "Step 3 of 16", the side menu and `new.html`.
6. The version is in the `footer` of every page. Change it in all of them. When the known problem is fixed, remove it from the end of `old.html` and from `old-item-add.html`.

### Pictures

- Each `part` has a `shot`, then a numbered list `do`. When a list continues the numbers of the one before, set both `start="4"` and `counter-reset:do 3`.
- A `shot` shows a close-up of a full picture, so nothing is cut or drawn by hand. `--x --y --w --h` is the part of the 1600 by 1000 picture to show. In each mark, `--a --b --c --d` is the left, top, width and height of the thing to press, in the same picture. Add `class="low"` to put the number under it, or `class="in"` when the thing is at the right edge.

Pictures are named `<workflow>-<step>-<what>.webp`, or `<workflow>-x-<what>.webp` for a problem.

GitHub Pages shows the `main` branch, so a push to `main` updates the site. Everything here is public: never add a real shop's data.
