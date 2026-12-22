"""Tests of the book.   python -m unittest discover tests   (from the root of the repository)

The maze test opens a browser and takes most of the time (some minutes). It is skipped when no browser is installed.
"""
import contextlib
import io
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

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
