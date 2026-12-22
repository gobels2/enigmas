# Enigmas

An activity book to print: a cover and 15 pages of mazes, sudokus, codes and logic, for children of about 7 years. The answers come in a second PDF. The text of the book is in Brazilian Portuguese.

Português: [README.md](README.md)

![The cover of the book, with two cats and a round maze, and the rocket maze in the answer book, with the way in red](assets/cover.png)

Download the PDF and print it. The child will:

1. **Find the way.** Five pages are mazes: with four doors, in rings, in a honeycomb and in the shape of a rocket.
2. **Think before writing.** Seven pages are logic: sudokus, clues, scales, secret sums, patterns, arrows, cubes and coordinates.
3. **Look closely.** Three pages mix tangled threads, 12 differences and a message in code.

A4 paper. Free for home and for class. No account, no sign-up.

| | | | |
|---|---|---|---|
| ![Cover of the book Enigmas, with two cats and a round maze](previews/00-capa.png) | ![Page 4: clues, scales and a race](previews/04.png) | ![Page 8: a maze in the shape of a rocket](previews/08.png) | ![Page 12: two equal cats and the game of 12 differences](previews/12.png) |

## Why this exists

I wanted an activity book in Portuguese with more logic in it, to print at home. I made this one with code, so that I could check each maze and each answer. It is for parents and teachers.

## What you need

- A printer and A4 paper
- A PDF reader, for example your browser

## Install

There is nothing to install. Download the PDF and print it:

- [Download the book](https://github.com/gobels2/enigmas/raw/main/pdf/enigmas.pdf) (cover and 15 pages)
- [Download the answers](https://github.com/gobels2/enigmas/raw/main/pdf/enigmas-gabarito.pdf) (the same 15 pages, with the answers in red)

The code is MIT. The pictures and the PDFs have their own rule, in [ART.md](ART.md): free for home and class, not for sale.

In the print window, choose A4 paper. If the printer cuts the edge, choose "Fit to page".

## Use

Each page has a note for the adult at the top ("Para o adulto"): what the page trains, and a tip. No page depends on another. You can print only the ones that you want.

| Page | What is on it |
|---|---|
| 1. Sudoku | Two sudokus of 4 with pictures and one of 6 with numbers |
| 2. Quatro entradas | A maze with four doors and one of seven rings |
| 3. Fios embolados | Seven threads to follow and six to colour |
| 4. Detetive | Who lives in each house, scales and a race, all from clues |
| 5. Na ordem certa | A maze with five stops and a honeycomb |
| 6. Contas secretas | Fruit that stands for numbers, pyramids and number machines |
| 7. Padrões | Number rows, grids with a missing piece and sequences |
| 8. O foguete | A maze in the shape of a rocket and a long maze |
| 9. Programador | Codes of numbers and arrows |
| 10. Blocos e formas | Cubes to count, pieces to turn and squares to count |
| 11. Labirinto gigante | Nine rings and four animals, and a maze with three doors |
| 12. Olho vivo | Two equal cats and 12 differences |
| 13. Coordenadas | Letter and number, and a hidden picture |
| 14. O grande labirinto | Four ways out and fish to count |
| 15. Desafio final | Counting by 3, a secret message and a picture to colour |

### Do you want to change the book?

This part is for a person who wants the child's name on the cover, or who wants to change the code. You need:

- [Python](https://www.python.org/downloads/) 3.12 or newer
- [Git](https://git-scm.com/downloads)
- [Google Chrome](https://www.google.com/chrome/)

On Windows, if the Python installer shows the option "Add python.exe to PATH", select it. Without it, PowerShell does not find the command `python`.

```
git clone https://github.com/gobels2/enigmas
cd enigmas
python -m pip install -r requirements.txt
```

It worked when you see a line that starts with `Successfully installed` or `Requirement already satisfied`.

```
python src/build_enigmas.py --nome "Ana"
```

It takes some minutes. The two files are in the folder `meu-livro`, inside the folder `enigmas`: `enigmas.pdf` and `enigmas-gabarito.pdf`. The cover says "Livro da Ana" (Ana's book). Without `--nome`, the cover has a line to write the name by hand. When the first name ends in "a", the cover uses "da". In other cases it uses "de". To choose, use `--artigo do`, `--artigo da` or `--artigo de`.

### Never used a terminal?

**Windows**

1. Press the Windows key, type `powershell` and press Enter.
2. Copy the first block above, right-click in the window to paste it, and press Enter.
3. Wait until the window shows a new empty line. Compare the text with the sentence below the block.
4. In the same window, paste the second block, put the name that you want in place of `Ana`, and press Enter.
5. When `Pronto` (ready) shows for the second time, type `explorer meu-livro` and press Enter. The folder with the two PDFs opens. It is at `%USERPROFILE%\enigmas\meu-livro`.

**macOS**

1. Press Command and Space, type `terminal` and press Enter.
2. Copy the first block above, press Command and V to paste it, and press Enter.
3. Wait until the window shows a new empty line. Compare the text with the sentence below the block.
4. In the same window, paste the second block, put the name that you want in place of `Ana`, and press Enter.
5. When `Pronto` (ready) shows for the second time, type `open meu-livro` and press Enter. The folder with the two PDFs opens. It is at `~/enigmas/meu-livro`.

On macOS, write `python3` in place of `python`.

## What it does not do

- It does not invent a new book each time. The pages are always the same, and only the cover changes.
- It has no levels. The 15 pages were made for about 7 years.
- Not every activity has only one answer. On page 9, part 3 has two right codes, and the answers show both.
- The text of the book is in Portuguese only.
- I tested the commands on Windows only.

## How it works

Each maze and each sudoku comes from a fixed number (a seed), so the book is the same every time. Sudokus, clues, fruit sums, pyramids and turned pieces go into the book only when the code finds one answer. In the sudokus and the pyramids, nobody needs to guess. The answer book uses the same data as the page.

Then `python src/check_enigmas.py` checks the mazes on the drawn page: the answer line must not cross a wall, and only the right door may lead to the end. The tests run with `python -m unittest discover tests`.

## Credits and licence

The code is MIT. See [LICENSE](LICENSE).

The paintings were made by AI, with Google Gemini. You may print and share the book for free, at home and in class. You may not sell it. See [ART.md](ART.md).

- [Fredoka](https://github.com/hafontia/Fredoka-One), [Nunito](https://github.com/googlefonts/nunito) and [Playwrite](https://github.com/TypeTogether/Playwrite): the letters of the book, SIL Open Font License 1.1
- [Playwright](https://github.com/microsoft/playwright-python) (Apache 2.0), [pypdf](https://github.com/py-pdf/pypdf) (BSD), [Pillow](https://github.com/python-pillow/Pillow) (MIT-CMU) and [NumPy](https://github.com/numpy/numpy) (BSD): used by the code, not included here

The Ohna name, mark and cover art are not part of the MIT licence.

Built by [Leo Göbel](https://github.com/gobels2) with Claude Code · [ohna.net](https://ohna.net)
