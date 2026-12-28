"""The four PDFs of an approved pack, made by code in memory: no Claude, nothing saved on disk."""
import logging
import re
import unicodedata
from pathlib import Path

from fontTools.ttLib import TTFont
from fpdf import FPDF

KINDS = ("lesson", "worksheet", "answer-key", "week-plan")

DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
WORK_SPACE = 40  # millimetres left empty under each worksheet question
FONT_FILES = {style: Path(__file__).with_name("fonts") / f"Poppins-{name}.ttf"
              for style, name in (("", "Medium"), ("B", "Bold"))}
for noisy in ("fpdf", "fontTools"):
    logging.getLogger(noisy).setLevel(logging.ERROR)

# ---- Text: only characters our font can draw ----

LETTERS = set.intersection(*(set(TTFont(file).getBestCmap()) for file in FONT_FILES.values()))
INSTEAD = {"₱": "PHP ", "→": "->", "←": "<-", "⁄": "/", "√": "sqrt "}
POWERS = "⁰¹²³⁴⁵⁶⁷⁸⁹"


def plain(text):
    """The text with everything the font lacks written another way, or as "?"."""
    text = unicodedata.normalize("NFC", "\n".join(str(text).splitlines()))
    # A power the font can't draw is written ^4, never as a plain 4.
    text = re.sub(f"[{POWERS}]+", lambda found: found[0] if all(ord(c) in LETTERS for c in found[0])
                  else "^" + unicodedata.normalize("NFKC", found[0]), text)
    out = ""
    for char in text:
        if char == "\n" or ord(char) in LETTERS:
            out += char
        elif char == "\t":
            out += " "
        elif unicodedata.category(char)[0] == "C" or "\ufe00" <= char <= "\ufe0f":
            continue  # control and other invisible characters
        else:
            other = INSTEAD.get(char) or unicodedata.normalize("NFKC", char).replace("⁄", "/")
            if unicodedata.decomposition(char).startswith("<fraction>") and out[-1:].isdigit():
                other = " " + other  # 2⅓ is "2 1/3", not "21/3"
            out += "".join(c if ord(c) in LETTERS else "?" for c in other)
    return out


def minutes(number):
    return f"{number} minute" if number == 1 else f"{number} minutes"


# ---- The page ----

class Page(FPDF):
    """A4 with margins wide enough that nothing is lost on Letter paper either."""

    def __init__(self, title, numbered):
        super().__init__(format="A4")
        self.numbered = numbered
        for style, file in FONT_FILES.items():
            self.add_font("Poppins", style, file)
        self.set_margins(20, 18)
        self.set_auto_page_break(True, margin=26)
        self.set_title(title)  # never the student's name in the file's information
        self.add_page()

    def footer(self):
        if self.numbered:
            self.set_y(-24)
            self.set_font("Poppins", "", 9)
            self.cell(0, 5, f"Page {self.page_no()}", align="C")

    def write_text(self, text, size=12, style="", after=2):
        """A paragraph from the left margin, wrapped, with its line breaks kept."""
        self.set_font("Poppins", style, size)
        self.multi_cell(0, size / 2, plain(text), align="L", new_x="LMARGIN", new_y="NEXT")
        self.ln(after)

    def blank(self, label, after):
        """A label with a line to write on."""
        top = self.get_y()
        self.write_text(label, after=after)
        start = self.l_margin + self.get_string_width(label) + 3
        self.line(start, top + 5, start + 65, top + 5)

    def height_of(self, text, size=12, style=""):
        self.set_font("Poppins", style, size)
        lines = self.multi_cell(0, size / 2, plain(text), align="L", dry_run=True, output="LINES")
        return len(lines) * size / 2


# ---- The four kinds ----

def lesson(page, pack):
    grade = pack["grade"].strip()
    if re.fullmatch("[0-9]{1,2}[A-Za-z]?", grade):  # "3" or "5B", but not "Kindergarten" or "Year 9"
        grade = f"grade {grade}"
    elif re.fullmatch("[0-9]{1,2}(st|nd|rd|th)", grade):
        grade = f"{grade} grade"
    page.write_text(pack["lesson"]["title"], 20, "B")
    page.write_text(f"For {pack['nickname']}, {grade}", 11, after=6)
    page.write_text(pack["lesson"]["text"], 12)


def questions_of(pack):
    return sorted(pack["worksheet"]["questions"], key=lambda q: q["id"])


def worksheet(page, pack):
    """The student's page: only the words of each question. Never the answers or the sums."""
    page.write_text(f"Worksheet: {pack['lesson']['title']}", 18, "B", after=5)
    page.write_text(f"Name: {pack['nickname']}", 12, after=4)
    page.blank("Date:", after=8)
    for number, question in enumerate(questions_of(pack), 1):
        words = f"{number}. {' '.join(question['words'].split())}"
        # A question and its space stay on one page.
        if page.will_page_break(page.height_of(words) + WORK_SPACE + 14):
            page.add_page()
        page.write_text(words)
        page.ln(WORK_SPACE)
        page.blank("Answer:", after=6)


def answer_key(page, pack):
    page.write_text(f"Answer key: {pack['lesson']['title']}", 18, "B", after=2)
    page.write_text(f"For {pack['nickname']}'s parent. Keep this away from the worksheet.", 11, after=8)
    for number, question in enumerate(questions_of(pack), 1):
        words = f"{number}. {question['words']}"
        sum_line = f"Sum: {question['sum']}"
        # The three lines of one question stay on one page.
        if page.will_page_break(page.height_of(words) + page.height_of(sum_line) + 16):
            page.add_page()
        page.write_text(words)
        page.write_text(sum_line)
        page.write_text(f"Answer: {pack['worksheet']['answer_key'][str(question['id'])]}", style="B", after=7)


def week_plan(page, pack):
    """A table of the seven days, with a box to tick for each task."""
    page.write_text(f"{pack['nickname']}'s week plan", 20, "B")
    page.write_text(pack["lesson"]["title"], 12, after=4)
    page.write_text(f"At most {minutes(pack['daily_limit'])} of this work on any one day.", after=6)
    widths = (25, 95, 50)  # day, what to do, free time
    page.set_font("Poppins", "B", 12)
    for width, head in zip(widths, ("Day", "What to do", "Free time")):
        page.cell(width, 10, head, border=1)
    page.ln()
    page.set_font("Poppins", "", 12)
    for day in DAYS:
        tasks = [f"{b['item'].capitalize()}, {minutes(b['minutes'])}"
                 for b in pack["week"]["blocks"] if b["day"] == day]
        height = 9 * max(len(tasks), 1) + 4
        if page.will_page_break(height):
            page.add_page()
        x, y = page.get_x(), page.get_y()
        page.cell(widths[0], height, day, border=1)
        page.rect(x + widths[0], y, widths[1], height)
        page.cell(widths[1], height)
        page.cell(widths[2], height, minutes(pack["free_minutes"].get(day, 0)), border=1)
        for row, task in enumerate(tasks or ["No work this day"]):
            top = y + 2 + 9 * row
            if tasks:
                page.rect(x + widths[0] + 4, top + 2, 5, 5)  # the box to tick
            page.set_xy(x + widths[0] + (12 if tasks else 2), top)
            page.cell(80, 9, plain(task))
        page.set_xy(x, y + height)


WRITERS = {"lesson": ("Lesson", lesson), "worksheet": ("Worksheet", worksheet),
           "answer-key": ("Answer key", answer_key), "week-plan": ("Week plan", week_plan)}


def make(kind, pack):
    """The PDF as bytes. pack: nickname, grade, goal, lesson, worksheet, week, free_minutes, daily_limit."""
    title, write = WRITERS[kind]
    page = Page(title, numbered=False)
    write(page, pack)
    if page.pages_count > 1:  # only now do we know; write it again with page numbers
        page = Page(title, numbered=True)
        write(page, pack)
    return bytes(page.output())
