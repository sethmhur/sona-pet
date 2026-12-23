# Sona Pet

Accessible tests and drills for Sona. Teachers make drills, practice
exercises, or tests. Students take them in plain GTK windows while
Linda reads each screen.

Sona Pet is a clean-room clone of the behavior described in the
public Teacher's Pet manuals. It uses none of the original code. All
program code and all sample lessons here are new work. See
RESEARCH.md for the research behind it.

## Start it

You need Python 3 with GTK 3 and GStreamer, which Sona ships.

    ./sona-pet

Other options:

    ./sona-pet --data ~/my-pet-data

Data lives in ~/.local/share/sona-pet unless you pass --data. The
program never leaves this computer.

## What it does

For students:

- Take drills (right or wrong at once, with more tries), tests
  (review and grade at the end), and continuous lessons (questions
  move on by themselves).
- Answer with the keyboard: pick choices, type blanks and essays,
  match pairs. F2 repeats the question.
- Go back and next freely. Answers save at each step, and open
  lessons wait on the home page.
- Hear sounds and see pictures with full text descriptions.
- Large print and high contrast in display options.

For teachers:

- Make tests with a title, introduction, presentation, order, time
  limit, tries, and per-type prompts.
- All eight question types: information, essay, fill in the blank,
  matching by number or letter, choice by number or letter, and
  true or false.
- Normal, random, and weighted (adapting) orders with pool counts.
- Pictures and sounds attach to any question.
- Students list with passwords. Records with scores, times, and
  each answer. Essays wait for your grade in the report.
- Validate, print, and JSON export and import (pictures and sounds
  travel inside the file).
- Results mail through your own mail app with one button.

Four sample lessons ship with the program, all new content.

## Tests

Display-free tests:

    python3 -m unittest discover -s tests

Display tests on a hidden screen (needs Xvfb, never your display):

    python3 tests/run_gui_tests.py

## Files

- sona_pet/models.py: questions, grading, ordering, scoring.
- sona_pet/session.py: lesson flow with no UI code.
- sona_pet/storage.py: JSON files for tests, users, records, sessions.
- sona_pet/samples.py: sample lessons with made tones and drawings.
- sona_pet/gtk_app.py: main window and navigation.
- sona_pet/gtk_student.py: home, login, take, review, report.
- sona_pet/gtk_teacher.py: tests, students, records, print.
- sona_pet/gtk_widgets.py: answer and media controls.
- sona_pet/gtk_audio.py: question sounds.
- sona_pet/gtk_env.py: finds this system's GTK bindings.
- tests: the test suite.
- RESEARCH.md: what Teacher's Pet does and how this clone matches it.
