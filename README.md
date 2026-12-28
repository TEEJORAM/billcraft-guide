# Billcraft guide

How to use Billcraft, step by step, with pictures: https://teejoram.github.io/billcraft-guide/

The shop, people and numbers in the pictures are made up.

| File | What it is |
| --- | --- |
| `index.html` | The start page: who are you? |
| `new-owner.html`, `new-counter.html` | The first day, as steps in order |
| `owner.html`, `counter.html` | Daily work, as questions that open |
| `style.css`, `images/` | The look and the pictures |
| `project/` | Not part of the guide: BillCraft's design screens (`design/`) and pull request review pictures (`changes/<change-id>/`) |

## Add or change something

1. Choose the page by who does the work. Counter staff should never have to read about work they cannot do.
2. For a new question, copy a `<details>` block, give it a new `id`, and write the question as a shop person would ask it.
3. For a new step, copy an `<li>` in `steps`. For a problem, copy one in `edges`. Change the picture name, the `alt` text, the heading and the sentences. Steps are numbered by themselves.
4. Keep it to one or two short sentences for each picture, with the button's name as the app shows it.
5. Change the date and the version at the bottom of `index.html`. When a known problem is fixed, remove it from the end of `owner.html`.

Pictures are named `<workflow>-<step>-<what>.webp`, or `<workflow>-x-<what>.webp` for a "What if…".

GitHub Pages shows the `main` branch, so a push to `main` updates the site. Everything here is public: never add a real shop's data.
