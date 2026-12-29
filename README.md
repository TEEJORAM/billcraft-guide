# Billcraft guide

How to use Billcraft, step by step, with pictures: https://teejoram.github.io/billcraft-guide/

The shop, people and numbers in the pictures are made up.

| File | What it is |
| --- | --- |
| `index.html` | The start page: new customer or old customer? |
| `new.html`, `new-01-…` to `new-16-…` | New customer: the 16 steps, one page each |
| `old.html` | Old customer: choose owner or counter |
| `owner.html`, `counter.html` | Daily work, as questions that open |
| `style.css`, `images/` | The look and the pictures |
| `fonts/` | IBM Plex Sans, the app's font, unchanged from IBM's `@ibm/plex-sans` 2.0.0 (SIL Open Font License, `fonts/OFL.txt`) |
| `project/` | Not part of the guide: BillCraft's design screens (`design/`) and pull request review pictures (`changes/<change-id>/`) |

## Add or change something

1. Choose the page by who does the work. Counter staff should never have to read about work they cannot do.
2. For a new question, copy a `<details>` block, give it a new `id`, and write the question as a shop person would ask it.
3. For a new step, copy an `<li>` in `steps`. For a problem, copy one in `edges`. Change the picture name, the `alt` text, the heading and the sentences. Steps are numbered by themselves.
4. Keep it to one or two short sentences for each picture, with the button's name as the app shows it.
5. Change the date and the version at the bottom of `index.html`. When a known problem is fixed, remove it from the end of `owner.html`.

### The New customer pages

- Each `new-` page has a `part` for every picture: a `shot`, then a numbered list `do`. When a list continues the numbers of the one before, set both `start="4"` and `counter-reset:do 3`.
- A `shot` shows a close-up of a full picture, so nothing is cut or drawn by hand. `--x --y --w --h` is the part of the 1600 by 1000 picture to show. In each mark, `--a --b --c --d` is the left, top, width and height of the thing to press, in the same picture. Add `class="low"` to put the number under it, or `class="in"` when the thing is at the right edge.
- After adding or removing a page, change the Back and Next links beside it, "Step 3 of 16" and `new.html`.

Pictures are named `<workflow>-<step>-<what>.webp`, or `<workflow>-x-<what>.webp` for a "What if…".

GitHub Pages shows the `main` branch, so a push to `main` updates the site. Everything here is public: never add a real shop's data.
