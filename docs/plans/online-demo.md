# Online demo

**Status: built on 2027-01-02, at the user's request** (DECISIONS 126). The request and the results are in the [archive](../handoff-archive.md), "Online demo".

## 1. What a visitor gets

A link in the README opens the real pages of AST in the browser, with five months of artificial training, a plan that is on, goals, cardio, the summary of a month and a proposal for the next workout. Nothing runs on a server, and nothing is stored, also not in the browser.

## 2. How it works

| Part | Decision |
| --- | --- |
| The pages | The same source. Only the start differs: `src/demo/main.tsx` sets the clock and the answers, then loads the same `App`. Vite puts it in place of `src/main.tsx` in the mode `demo`, so the ordinary build never sees it |
| The answers | `fetch` is replaced before the application loads. It looks for the request (method, address with sorted parameters, and a checksum of the body) in `demo/index.json` and gets the file with the answer. Each answer is its own file, loaded when a page asks for it |
| Which answers | A browser opens the demo with the real backend behind it (`scripts/serve_online_demo.py`) and follows every link and every address of `src/navigation.ts`. Of the pages for single days, to which the calendar of a year leads, it opens one, because all use the same answers. On each page it tries every choice of every list and every button that leads to a request, also in combination. What the pages asked for is saved. A page that no link and no address reaches stops the build |
| Search of the library | Answers for the beginnings of every name and of every word in it, worked out by the backend |
| Today | The last day of the data, 2026-12-16. The browser and the backend get the same fixed clock |
| The data | `seed_demo.py` unchanged, with a plan since the last block, saved targets, and two accepted proposals on top |
| What is not there | A change, or a combination that was not prepared, gets an ordinary refusal with a calm text and a link to the installation. The workout screen keeps entries in the browser, so starting one is refused as well |
| Publication | GitHub Pages from the workflow "Verify", on `main` only, after all its jobs |

## 3. What the tests prove

1. The ordinary build has no module, text or data of the demo.
2. Every page opens from the published files, without a backend: no error in the console, no request to another address, no message of the demo instead of a page.
3. Lists, months, modules and filters work; saving, an unprepared day and a start of a workout give the message with the link.
4. Numbers on the pages agree with the backend on the same database.
5. The files have only labelled synthetic records, and no path, user or computer name of the machine that built them.
6. The address of a folder, a reload, a phone, a PC and the keyboard.
