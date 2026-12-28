# Research: APH Teacher's Pet and the Sona clone

This file records what Teacher's Pet is, what it does, and how the
Sona clone copies its behavior without copying its code.

Everything here comes from public sources only:

- The Teacher's Pet desktop User's Manual on tech.aph.org (2000-2011).
- The Teacher's Pet Online product page on aph.org.
- The Teacher's Pet Online User Guide on tech.aph.org (2021).
- The Perkins School review of Teacher's Pet Online.
- The Sona site at sonalinux.com.

No original Teacher's Pet code was seen or used. All clone code and
all sample lessons in this project are new work.

## What Teacher's Pet is

Teacher's Pet is an accessible test creation and giving program. It
is for parents or teachers who make drills, practice exercises, or
tests for blind and low vision students.

There are two versions:

- The desktop version for Windows (CD-ROM, self-voicing, works
  without a screen reader).
- Teacher's Pet Online (free web app, works with the platform
  screen reader and with braille displays).

Both versions let a teacher build a pool of questions, let a student
answer them with the keyboard, and keep records of each session.

## Desktop version: document settings

Each drill or test document has these settings:

- Title (up to 255 characters) and an introduction screen.
- Presentation: drill, test, or continuous.
- Sequence: normal, random, or weighted.
- Number of questions taken from the pool (random and weighted only).
- Time limit in minutes (optional).
- Number of tries (drill and continuous, default 3).
- Seconds until repeat (default 40).
- Answer prompt text for each question type.
- A folder holding the document plus its images and sounds.

Presentation meanings:

- Drill: the student gets right or wrong feedback at once. A wrong
  answer repeats the question until tries run out. Then the program
  shows the answer and moves on.
- Test: no feedback until the end. The student can review and change
  answers, then grade the test.
- Continuous: the program reads the question, waits some seconds,
  then repeats it or tells the answer, then moves on by itself.

Sequence meanings:

- Normal: every question in document order.
- Random: questions in random order, with an optional smaller count.
- Weighted: the order adapts to the student. Two right answers in a
  row move to a harder question. Two wrong answers in a row move to
  an easier one. Each question has a weight (difficulty).

## Desktop version: question types

There are eight question types:

- Information (no answer, just shows text, sound, or a picture).
- Essay (free text, the teacher grades it by hand).
- Fill in the blank (typed answer, many accepted answers allowed).
- Matching by number.
- Matching by letter.
- Multiple choice by number.
- Multiple choice by letter.
- True or false.

Each question can also carry an explanation of the answer, a weight,
pictures, and trailing audio. A question can have recorded speech
that replaces the built-in voice ("audio is exact text").

Default answer prompts from the manual:

- Information: "Information"
- Essay: "Enter answer"
- Fill in the blank: "Enter answer"
- Matching by letter: "Select matching answer"
- Matching by number: "Select matching answer"
- Multiple choice by letter: "Choose one of the following"
- Multiple choice by number: "Choose one of the following"
- True or False: "Select True or False"

Fill in the blank grading accepts any of the listed answers, so the
teacher lists each wording, such as "Washington" and
"George Washington". Essay answers are never auto graded.

## Desktop version: student side

- The program opens the last document, or lists drills and tests.
- The student reads the introduction, then answers question by
  question, moving back and next freely.
- Multiple choice: type the number or letter, or use arrow keys.
- True or false: arrow keys, or T for true and F for false.
- Fill in the blank and essay: type with normal editing keys.
- Enter sends the answer.
- At the end of a test, a review screen offers one more pass before
  grading.

Keys from the manual:

- F1 help, F2 repeat the question, F6 move across images, F7 enlarge
  an image, F8 shrink an image, F12 speech on, Shift+F12 speech off.
- Ctrl+L log in, Ctrl+O open a file, Ctrl+T options, Ctrl+M menu,
  Ctrl+N new document, Ctrl+PageUp and Ctrl+PageDown move back/next.
- Alt+F4 exits.

Options: speech on or off with voice choice, fonts, text colors,
image filters (rotate, opacity, grayscale, X-ray, mirror, invert),
and button bar display.

## Desktop version: teacher side

- Log in as "admin" to unlock the test tools. The manual strongly
  advises setting an admin password.
- The question pool screen lists questions and offers add, insert,
  edit, delete, and preview.
- The Tools menu holds the user list, records, validation, and
  folders. The File menu holds new, open, delete, print, and print
  document.
- The user list adds and deletes students and sets passwords. There
  is a "set defaults" step that clears all users for a new term.
- Records show each session per student: date and time, percent
  correct, and total time. Details show each question with the
  student's answer. Records can be deleted per item, per student,
  or all at once.
- Validate checks that a document is sound and that its sounds and
  pictures are present.
- Print prints one question. Print document prints the whole set.

## Online version: what changed

Teacher's Pet Online keeps the same idea but as a web app:

- Home page: Take a Test, Create a Test, Edit a Test, Import and
  Export Tests, Contact Us.
- It works with the platform screen reader instead of self-voicing.
- Five question types: multiple choice, fill in the blank, true or
  false, essay, and matching.
- Tests carry a title, a description, a password, and a teacher
  email for results.
- Import and export use JSON files.
- Taking a test: answer, move next or previous, pick any question
  from a list, then submit. The report shows the grade, each
  question, the right answer, the student answer, the explanation,
  and the weight.
- Results are emailed to the teacher with a tester ID. The Perkins
  review warns that leaving before submit loses the answers.
- It ships with 12 sample lessons: capitals, spelling sets, braille
  letters, animal names, and shortcut keys.

## What Sona needs

Sona is a free Linux system for blind and low vision people, built
on NixOS. Key facts from sonalinux.com:

- The Linda screen reader talks from the first start. Linda is NVDA
  brought to Linux, so NVDA keys mostly work.
- Sona ships a desktop made for keyboard and screen reader, email,
  a web browser, music, TeamTalk, games, and dictation.
- Sona Manager gives plain windows for settings, sound, Wi-Fi, and
  help. The user should never need a command line.
- Sona programs are built around Linda.

So the Sona clone must:

- Work with Linda, not talk over it. That means normal accessible
  windows (or pages) and no second speech of its own.
- Run from the keyboard alone.
- Install with nothing extra. Sona is NixOS, so a program that
  needs only Python from the standard library is ideal.
- Use large print and high contrast options for low vision users.

## Clone design decisions

- GTK desktop app, like Sona's own programs. Plain windows with
  normal labeled controls, so Linda reads them through AT-SPI.
  The lesson rules live in UI-free modules so any front end can
  use them.
- Python with the GTK, GStreamer, and Rsvg pieces Sona ships. No
  pip packages, so nothing to install.
- Data as plain JSON files: one file per test, one users file, one
  records file. Import and export move those JSON files around.
- Passwords stored hashed (PBKDF2 from hashlib), never plain.
- Sample lessons are new content written for this project, with
  tones made by the wave module and drawings made as hand-written
  SVG files. Nothing copied from APH lessons.
- Email results through the user's own mail app with a prefilled
  message, since a local program has no mail server of its own.

## Behavior copied, feature by feature

- Drill, test, and continuous presentation.
- Normal, random, and weighted sequences with pool subset counts.
- All eight desktop question types (matching and choice each come
  in number and letter style).
- Tries, time limit, repeat seconds, per-type answer prompts.
- Introductions, explanations, weights, images, and audio.
- Student login, admin teacher area, user list, records with
  details and deletes, validation, print views, and built-in help.
- Essay answers stay ungraded until the teacher grades them.
- JSON import and export.

## Deliberate differences from the original

- No self-voicing speech of its own. Linda reads the windows. F2
  and the repeat button move focus back to the question instead of
  starting a second voice.
- Question text always shows, even when audio is attached, because
  the screen reader and braille display need the text.
- Image filters from the desktop are replaced by smaller and larger
  display sizes plus full alt text. Rotation and color filters are
  desktop zoom work.
- Results mail uses a prefilled email from the user's own mail app.
- Continuous mode auto-advance uses a timer with a manual continue
  path on every question.


