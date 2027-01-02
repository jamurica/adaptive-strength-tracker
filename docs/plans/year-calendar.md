# The calendar of a year

**Status: built on 2027-01-02, at the user's request** (DECISIONS 128).

## 1. What the user decided

| # | Rule |
| --- | --- |
| 1 | In **History** a view of a year: one cell for each day, in weeks from Monday. |
| 2 | It tells a strength workout, cardio and both apart, also without colour. The strength of the colour is **only** the number of counted sets, with a legend. |
| 3 | A cell leads to its day. With the mouse, the keyboard and on a phone its date, sets and cardio can be read. Steps between the years with data. |
| 4 | Below only facts: workouts, weeks with a workout, sets, cardio entries. **No run of days or weeks, no reward and no reproach for a pause.** A lighter week is marked. |
| 5 | The numbers are those of Month summary and History. No migration. It is in the online demo too. |

## 2. The numbers

`GET /analytics/year` (`year_calendar.py`) counts nothing in a way of its own:

- **Workouts** are the completed ones, as in Month summary. A draft is in History and is not counted here.
- **Sets** count by `volume_exclusion`: no warm-ups, no failed attempts and no set without a repetition (DECISIONS 034).
- **Weeks** are weeks from Monday with a workout on a day of this year. A week over the turn of a year counts in both, as a week over the turn of a month does in Month summary.
- **Cardio** is the number of entries.
- Nothing after today is shown. Two workouts of a day are one cell with the sets of both.

Without a choice the newest year with a workout or cardio is shown, so in the first days of January it is not an empty page.

## 3. The page

- **Marks.** A filled cell is a strength workout, a dot is cardio, a filled cell with a dot is both, and a dashed frame is a day of a lighter week. Without colour the filling and the dot stay.
- **Colours.** 1–9, 10–14, 15–19 and 20 or more sets, lighter with more sets. The limits are the same in every year and say nothing about what is enough. Every step has a contrast of at least 3 to 1 with the page and 1.6 to 1 with the next one; the number itself stands in words.
- **Reading a day.** One line above the calendar names the day under the pointer, the day with the focus, or the day that was tapped. The second tap opens it. On a narrow screen the line stays at the top while the year goes by below it. The Tab key stops once in the calendar, and the arrow keys, Home and End go on from there.
- **Wide and narrow.** Where there is room a week is a column. On a phone a week is a row, so a cell is large enough for a finger and nothing scrolls sideways.
- **The day.** `#/history/day/2026-12-01` is the calendar of Training history with the day chosen, now with its cardio below.

## 4. Checks

1. Every month of the demo: workouts, weeks, sets and cardio equal Month summary. Every day equals Training history and Cardio.
2. A leap year, a year of 54 weeks, the turn of a year, two workouts in one day, an empty year and an empty log.
3. Another owner sees nothing.
4. The words of the page hold no run, no reward and no reproach.
5. Mouse, keyboard, touch, and no page wider than the screen at 320 to 412 px.
