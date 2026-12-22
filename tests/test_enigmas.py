"""Tests of the book.   python -m unittest discover tests   (from the root of the repository)

The maze test opens a browser and takes most of the time (some minutes). It is skipped when no browser is installed.
"""
import contextlib
import io
import pathlib
import re
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

import playwright.sync_api
import pypdf

import build_enigmas as book
import check_enigmas
import helpers

LIMIT = 15_000_000      # bytes, for each PDF

ART = {
    "cat-back.jpg", "cat-behind.jpg", "cat-jump.jpg", "cat-lick.jpg", "cat-lie.jpg", "cat-pair.jpg", "cat-reach.jpg",
    "cat-sit.jpg", "cat-sleep.jpg", "cat-stand.jpg", "cat-stretch.jpg", "cat-walk.jpg", "cats-1.jpg", "colorir-gatos.png",
    "pic-abelha.jpg", "pic-arvore.jpg", "pic-aviao.jpg", "pic-balao.jpg", "pic-banana.jpg", "pic-bola.jpg",
    "pic-borboleta.jpg", "pic-cachorro.jpg", "pic-caixa.jpg", "pic-caminha.jpg", "pic-casa.jpg", "pic-coelho.jpg",
    "pic-cogumelos.jpg", "pic-estrela.jpg", "pic-flor.jpg", "pic-gato.jpg", "pic-ilha.jpg", "pic-lago.jpg",
    "pic-laranja.jpg", "pic-leite.jpg", "pic-lua.jpg", "pic-maca.jpg", "pic-moita.jpg", "pic-morango.jpg",
    "pic-navio.jpg", "pic-nuvem.jpg", "pic-osso.jpg", "pic-ourico.jpg", "pic-pato.jpg", "pic-peixe.jpg", "pic-pera.jpg",
    "pic-pipa.jpg", "pic-rato.jpg", "pic-sol.jpg", "pic-tartaruga.jpg", "pic-uva.jpg", "tuxedo-yarn.jpg",
    "yarn-1.jpg", "yarn-2.jpg", "yarn-3.jpg", "yarn-4.jpg", "yarn-5.jpg", "yarn-6.jpg", "yarn-7.jpg",
}


class Puzzles(unittest.TestCase):
    def test_every_maze_has_a_path(self):
        try:
            result = check_enigmas.check(say=lambda line: None)
        except book.NoBrowser as problem:
            self.skipTest(str(problem))
        self.assertEqual(result.crossings, [])
        self.assertEqual(result.reached, check_enigmas.EXPECTED)

    def test_same_seed_gives_the_same_puzzles(self):
        def puzzles(seed):
            with contextlib.redirect_stdout(io.StringIO()):     # a search prints the seed that passed
                return helpers.carve(12, 12, seed, 0.6), book.sudoku6(0, 0, 10, seed, 14), helpers.count_maze(0, 0, 10, 9, 6, seed, 20, 3)

        self.assertEqual(puzzles(4), puzzles(4))
        self.assertNotEqual(puzzles(4), puzzles(400))

    def test_the_whole_book_is_the_same_twice(self):
        self.assertEqual(book.build_html(), book.build_html())

    def test_answers_are_in_the_answer_book_only(self):
        self.assertNotIn(helpers.ANS, book.build_html())
        self.assertNotIn("RESPOSTAS", book.build_html())
        answers = book.build_html(answers=True).split('<section class="page">')[1:]
        self.assertEqual(len(answers), 15)
        for number, sheet in enumerate(answers, 1):
            self.assertGreater(sheet.count(helpers.ANS), 1, f"page {number} shows no answer")


def shortest_codes(bushes: set, cols: int, rows: int, at: tuple, goal: tuple) -> set:
    """Every code of the fewest commands from at to goal, by trying each run of each length."""
    ways = {"R": (1, 0), "L": (-1, 0), "D": (0, 1), "U": (0, -1)}
    axis = {"R": 0, "L": 0, "D": 1, "U": 1}
    codes = [((), at)]
    while codes:
        longer = []
        for code, (c, r) in codes:
            for way, (dc, dr) in ways.items():
                if code and axis[way] == axis[code[-1][1]]:     # the same way again is one command, and back is a waste
                    continue
                for n in range(1, max(cols, rows)):
                    cell = (c + n * dc, r + n * dr)
                    if not (0 <= cell[0] < cols and 0 <= cell[1] < rows) or cell in bushes:
                        break
                    longer.append((code + ((n, way),), cell))
        found = {code for code, cell in longer if cell == goal}
        if found:
            return found
        codes = longer
    return set()


class DogAndBone(unittest.TestCase):
    """Page 9, part 3, read from the drawn page: the board, and the red codes of the answer book."""

    def setUp(self):
        self.sheet = book.build_html(answers=True).split('<section class="page">')[9]
        x0, y0, cell = 14, 226, 12
        size = f'{cell - 1.4:.2f}'
        spots = re.findall(rf'pic-moita\.jpg" x="([\d.]+)" y="([\d.]+)" width="{size}"', self.sheet)
        self.bushes = {(round((float(x) - x0) / cell), round((float(y) - y0) / cell)) for x, y in spots}

    def test_the_answers_print_every_shortest_code(self):
        self.assertEqual(len(self.bushes), 7)
        rows = {}
        for y, n, turn in re.findall(rf'<text x="[\d.]+" y="([\d.]+)" [^>]*fill="{helpers.ANS}">(\d)</text><g [^>]*><path transform="rotate\((\d+) ',
                                     self.sheet):
            rows.setdefault(y, []).append((int(n), {"0": "R", "90": "D", "180": "L", "270": "U"}[turn]))
        printed = [tuple(code) for code in rows.values()]
        self.assertEqual(len(printed), len(set(printed)))
        self.assertEqual(set(printed), shortest_codes(self.bushes, 8, 4, (0, 0), (7, 0)))
        self.assertIn(f"Use {len(printed[0])} comandos", self.sheet)

    def test_the_book_does_not_tell_that_there_are_two(self):
        self.assertIn("duas respostas certas", self.sheet)
        self.assertNotIn("duas respostas certas", book.build_html())


class Command(unittest.TestCase):
    """The command itself, with no real build."""

    def run_main(self, *args, **patches):
        with mock.patch.object(sys, "argv", ["build_enigmas.py", *args]), contextlib.redirect_stdout(io.StringIO()):
            with mock.patch.multiple(book, main=book.main, **patches):
                book.main()

    def message(self, *args, **patches):
        with self.assertRaises(SystemExit) as stop:
            self.run_main(*args, **patches)
        self.assertIsInstance(stop.exception.code, str)
        self.assertEqual(len(stop.exception.code.splitlines()), 1, stop.exception.code)
        return stop.exception.code

    def test_a_name_never_goes_to_the_pdf_folder(self):
        self.assertEqual(book.folder_for(None, None), ROOT / "pdf")
        self.assertEqual(book.folder_for("  ", None), ROOT / "pdf")
        self.assertEqual(book.folder_for("Ana", None), ROOT / "meu-livro")
        self.assertEqual(book.folder_for("Ana", pathlib.Path("x")), pathlib.Path("x"))
        self.assertIn("meu-livro/", (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines())

    def test_the_command_writes_where_folder_for_says(self):
        with tempfile.TemporaryDirectory() as folder:
            outs = []

            def fake(html, out):
                outs.append(out)
                out.write_bytes(b"x")

            self.run_main("--nome", "Ana", ROOT=pathlib.Path(folder), print_pdf=fake)
            self.assertEqual(outs, [pathlib.Path(folder) / "meu-livro" / name for name in ("enigmas.pdf", "enigmas-gabarito.pdf")])
            self.assertFalse((pathlib.Path(folder) / "pdf").exists())

    def test_a_file_in_place_of_the_folder(self):
        self.assertIn("pasta", self.message("--saida", str(ROOT / "LICENSE")))

    def test_no_browser_gives_one_line(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertIn("navegador", self.message("--saida", folder, launch=mock.Mock(side_effect=book.NoBrowser("Nenhum navegador"))))

    def launch(self, *problems):
        chromium = mock.Mock()
        chromium.launch.side_effect = [playwright.sync_api.Error(p) if isinstance(p, str) else p for p in problems]
        return book.launch(chromium)

    def test_missing_browsers_are_named_as_missing(self):
        with self.assertRaisesRegex(book.NoBrowser, "Instale"):
            self.launch("BrowserType.launch: Executable doesn't exist at x", *["BrowserType.launch: Chromium distribution 'y' is not found at y"] * 2)

    def test_a_browser_that_fails_to_start_shows_its_error(self):
        with self.assertRaisesRegex(book.BrowserProblem, "Access denied") as caught:
            self.launch("BrowserType.launch: Executable doesn't exist at x", "BrowserType.launch: Closed\nBrowser logs:\n[pid=7][err] Access denied\nmore",
                        "BrowserType.launch: Chromium distribution 'y' is not found at y")
        self.assertNotIsInstance(caught.exception, book.NoBrowser)

    def test_the_next_browser_is_tried(self):
        self.assertEqual(self.launch("BrowserType.launch: Access denied", 42), 42)


class Cover(unittest.TestCase):
    def test_name_reaches_the_cover(self):
        cover = book.cover(nome="Ana")
        self.assertIn("Livro da Ana", cover)
        self.assertNotIn("Nome:", cover)

    def test_no_name_keeps_the_blank_line(self):
        cover = book.cover(nome=None)
        self.assertIn("Nome:", cover)
        self.assertNotIn("Livro d", cover)

    def test_the_article_can_be_chosen(self):
        self.assertEqual(book.owner_line("Rui"), "Livro de Rui")
        self.assertEqual(book.owner_line("Rui", "do"), "Livro do Rui")
        self.assertEqual(book.owner_line(" Ana  Montes "), "Livro da Ana Montes")

    def test_a_name_with_signs_does_not_break_the_page(self):
        self.assertIn("Livro de &lt;Rui&gt; &amp; Ana", book.cover(nome="<Rui> & Ana", artigo="de"))


class Files(unittest.TestCase):
    def test_art_folder_holds_only_listed_files(self):
        self.assertEqual({p.name for p in (SRC / "art").iterdir()}, ART)

    def test_every_picture_is_used(self):
        drawn = set(re.findall(r'href="art/([^"]+)"', book.build_html() + book.build_html(answers=True)))
        self.assertEqual(drawn | {"cat-pair.jpg"}, ART)     # cat-pair.jpg is the source of colorir-gatos.png

    def test_pdfs_are_under_15_mb(self):
        for name in ("enigmas.pdf", "enigmas-gabarito.pdf"):
            self.assertLess((ROOT / "pdf" / name).stat().st_size, LIMIT, name)

    def test_pdfs_have_their_pages_and_no_trace_of_a_computer(self):
        for name, pages in (("enigmas.pdf", 16), ("enigmas-gabarito.pdf", 15)):
            reader = pypdf.PdfReader(ROOT / "pdf" / name)
            self.assertEqual(len(reader.pages), pages, name)
            self.assertEqual(set(reader.metadata), {"/Title"}, name)
            self.assertIsNone(reader.xmp_metadata, name)

    def test_every_font_has_its_licence(self):
        for font in (SRC / "fonts").glob("*.woff2"):
            licence = SRC / "fonts" / f"{font.name.split('-')[0]}-OFL.txt"
            self.assertIn("SIL OPEN FONT LICENSE", licence.read_text(encoding="utf-8"), font.name)


if __name__ == "__main__":
    unittest.main()
