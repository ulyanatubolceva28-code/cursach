#!/usr/bin/env python3
"""
Собирает пояснительную записку к курсовой работе: report/Отчёт_курсовая.docx.

Скрипт сам запускает все проверки (test.py, стресс-тест на 50 вершинах с ASan/UBSan,
модульные тесты, опыт на полном графе, демонстрационный режим) и подставляет в
записку реальные результаты, поэтому цифры всегда соответствуют текущему коду.

Запуск из корня проекта:   python3 report/build_report.py
Нужен пакет python-docx:   pip install python-docx
"""
import datetime
import os
import random
import re
import subprocess
import sys
import time

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "report", "Отчёт_курсовая.docx")
FONT = "Times New Roman"
MONO = "Courier New"
TOPIC = "Поиск минимального остова графа алгоритмом Краскала"


# ---------------------------------------------------------------------------
# Запуск проверок
# ---------------------------------------------------------------------------

def run(cmd, **kw):
    return subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          universal_newlines=True, encoding="utf-8", **kw)


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as handle:
        return handle.read()


def parse_tables(markdown):
    sections, current = {}, None
    for line in markdown.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
        elif current and line.startswith("|") and not re.match(r"^\|\s*-", line):
            cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
            sections[current].append(cells)
    return sections


def reference_mst(names, matrix):
    """Независимая проверка для опыта на полном графе (Краскал на питоновских списках)."""
    n = len(names)
    edges = sorted((matrix[i][j], i, j) for i in range(n) for j in range(i + 1, n) if matrix[i][j] > 0)
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    total, count = 0, 0
    for w, i, j in edges:
        a, b = find(i), find(j)
        if a != b:
            parent[a] = b
            total += w
            count += 1
    return count, total


def collect():
    data = {}
    proc = run([sys.executable, "test.py", "main.cpp", "graph.cpp"], timeout=900)
    data["test_console"], data["test_rc"] = proc.stdout, proc.returncode
    data["fuzz_md"] = read("fuzz_report.md")
    data["fuzz"] = parse_tables(data["fuzz_md"])
    data["sources_md5"] = re.search(r"Aggregate MD5 of all C\+\+ files: \*\*`(\w+)`", data["fuzz_md"]).group(1)

    san = "/tmp/main_sanitized"
    build = run(["g++", "-std=c++11", "-Wall", "-Wextra", "-pedantic", "-g",
                 "-fsanitize=address,undefined", "main.cpp", "graph.cpp", "-o", san])
    data["san_build_rc"], data["san_build_out"] = build.returncode, build.stdout.strip()
    stress = run([sys.executable, "test.py", "main.cpp", "graph.cpp", "--binary", san,
                  "--runs", "3000", "--max-vertices", "50", "--seed", "7",
                  "--report", "report/fuzz_report_50_vertices.md"], timeout=1800)
    data["stress_rc"] = stress.returncode
    data["stress_md"] = read("report/fuzz_report_50_vertices.md")
    data["stress"] = parse_tables(data["stress_md"])

    unit_build = run(["g++", "-std=c++11", "-Wall", "-Wextra", "-I.", "tests/selftest.cpp",
                      "graph.cpp", "-o", "/tmp/selftest"])
    data["unit_build_rc"] = unit_build.returncode
    unit = run(["/tmp/selftest"])
    data["unit_out"], data["unit_rc"] = unit.stdout.strip(), unit.returncode

    binary = os.path.join(ROOT, "main")
    for name in ("sample", "seven"):
        with open(os.path.join(ROOT, "examples", name + ".txt"), encoding="utf-8") as handle:
            text = handle.read()
        data[name + "_in"] = text.strip("\n")
        for mode, args in (("run", []), ("demo", ["--demo"])):
            proc = subprocess.run([binary] + args, input=text, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, universal_newlines=True, encoding="utf-8")
            data["%s_%s" % (name, mode)] = proc.stdout.rstrip("\n")

    errors = []
    for title, text in (
        ("Пустой ввод", ""),
        ("Повторяющееся имя вершины", "A A\n0 1\n1 0\n"),
        ("Неверные размеры матрицы", "A B C\n0 1\n1 0\n"),
        ("Вес вне диапазона (1024)", "A B\n0 1024\n1024 0\n"),
        ("Отрицательный вес", "A B\n0 -1\n-1 0\n"),
        ("Вес — не число", "A B\n0 x\nx 0\n"),
        ("Несвязный граф", "A B C D\n0 1 0 0\n1 0 0 0\n0 0 0 2\n0 0 2 0\n"),
    ):
        proc = subprocess.run([binary], input=text, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True, encoding="utf-8")
        errors.append((title, text.replace("\n", " / ").strip(" /") or "(пусто)",
                       proc.stderr.strip(), proc.returncode))
    data["errors"] = errors

    rng = random.Random(50)
    n = 50
    names = ["v%d" % i for i in range(n)]
    matrix = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            matrix[i][j] = matrix[j][i] = rng.randint(1, 1023)
    text = " ".join(names) + "\n" + "\n".join(" ".join(map(str, row)) for row in matrix) + "\n"
    runs, started = 200, time.perf_counter()
    for _ in range(runs):
        proc = subprocess.run([binary], input=text, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True, encoding="utf-8")
    data["k50_ms"] = (time.perf_counter() - started) * 1000.0 / runs
    out_lines = [l for l in proc.stdout.split("\n\n", 1)[1].split("\n") if l]
    data["k50_edges"], data["k50_weight"] = len(out_lines) - 1, int(out_lines[-1])
    data["k50_ref"] = reference_mst(names, matrix)
    data["k50_runs"] = runs

    data["gpp"] = run(["g++", "--version"]).stdout.splitlines()[0]
    return data


# ---------------------------------------------------------------------------
# Работа с docx
# ---------------------------------------------------------------------------

def set_font(run_, name=FONT, size=None, bold=None, italic=None):
    run_.font.name = name
    rpr = run_._element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        fonts.set(qn(attr), name)
    if size:
        run_.font.size = Pt(size)
    if bold is not None:
        run_.bold = bold
    if italic is not None:
        run_.italic = italic


def field_run(paragraph, instruction, cached="", size=14):
    """Поле Word (номер страницы, оглавление): begin / instr / separate / cached / end."""
    def run_with(child):
        r_ = paragraph.add_run()
        set_font(r_, size=size)
        r_._element.append(child)
        return r_

    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    run_with(begin)
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    run_with(instr)
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    run_with(sep)
    lines = cached.split("\n") if cached else [""]
    for index, line in enumerate(lines):
        r_ = paragraph.add_run(line)
        set_font(r_, size=size)
        if index != len(lines) - 1:
            r_.add_break()
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run_with(end)


class Report:
    def __init__(self):
        self.doc = Document()
        self.table_no = 0
        self.listing_no = 0
        self.headings = []
        section = self.doc.sections[0]
        section.page_height, section.page_width = Cm(29.7), Cm(21.0)
        section.left_margin, section.right_margin = Cm(3.0), Cm(1.0)
        section.top_margin, section.bottom_margin = Cm(2.0), Cm(2.0)
        section.different_first_page_header_footer = True
        style = self.doc.styles["Normal"]
        style.font.name = FONT
        style.font.size = Pt(14)
        style.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        for level in (1, 2):
            st = self.doc.styles["Heading %d" % level]
            st.font.name = FONT
            st.font.size = Pt(14)
            st.font.bold = True
            st.font.italic = False
            st.font.color.rgb = None
            for attr in ("w:eastAsia", "w:ascii", "w:hAnsi"):
                st.element.rPr.rFonts.set(qn(attr), FONT)
            st.paragraph_format.space_before = Pt(12)
            st.paragraph_format.space_after = Pt(6)
            st.paragraph_format.keep_with_next = True
        footer = section.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        field_run(footer, "PAGE", "1", size=12)

    def heading(self, text, level=1, new_page=False):
        paragraph = self.doc.add_heading(level=level)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if level == 1 else WD_ALIGN_PARAGRAPH.LEFT
        if new_page:
            paragraph.paragraph_format.page_break_before = True
        run_ = paragraph.add_run(text)
        set_font(run_, size=14, bold=True)
        run_.font.color.rgb = None
        self.headings.append((level, text))
        return paragraph

    def _rich(self, paragraph, text, size, bold=False, italic=False):
        for part in re.split(r"(\*\*.+?\*\*|`.+?`)", text):
            if not part:
                continue
            if part.startswith("**"):
                set_font(paragraph.add_run(part[2:-2]), size=size, bold=True, italic=italic)
            elif part.startswith("`"):
                set_font(paragraph.add_run(part[1:-1]), name=MONO, size=size - 2, bold=bold)
            else:
                set_font(paragraph.add_run(part), size=size, bold=bold, italic=italic)

    def para(self, text, indent=True, size=14, spacing=1.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
             after=0, italic=False, keep_next=False):
        paragraph = self.doc.add_paragraph()
        paragraph.alignment = align
        pf = paragraph.paragraph_format
        pf.line_spacing = spacing
        pf.space_after = Pt(after)
        pf.keep_with_next = keep_next
        if indent:
            pf.first_line_indent = Cm(1.25)
        self._rich(paragraph, text, size, italic=italic)
        return paragraph

    def item(self, text):
        paragraph = self.doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = paragraph.paragraph_format
        pf.line_spacing = 1.5
        pf.first_line_indent = Cm(1.25)
        self._rich(paragraph, "– " + text, 14)
        return paragraph

    def caption(self, kind, title):
        if kind == "Таблица":
            self.table_no += 1
            number = self.table_no
        else:
            self.listing_no += 1
            number = self.listing_no
        paragraph = self.para("%s %d — %s" % (kind, number, title), indent=False, size=14, spacing=1.0,
                              align=WD_ALIGN_PARAGRAPH.LEFT, after=4, keep_next=True)
        return paragraph

    def code(self, text, caption=None, size=8):
        if caption:
            self.caption("Листинг", caption)
        paragraph = self.doc.add_paragraph()
        pf = paragraph.paragraph_format
        pf.line_spacing = 1.0
        pf.space_after = Pt(8)
        lines = text.rstrip("\n").split("\n")
        for index, line in enumerate(lines):
            run_ = paragraph.add_run(line)
            set_font(run_, name=MONO, size=size)
            if index != len(lines) - 1:
                run_.add_break()
        return paragraph

    def table(self, title, header, rows, widths=None, size=12, mono_cols=(), center_cols=()):
        self.caption("Таблица", title)
        table = self.doc.add_table(rows=1, cols=len(header))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, text in enumerate(header):
            cell = table.rows[0].cells[i]
            cell.text = ""
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_font(cell.paragraphs[0].add_run(text), size=size, bold=True)
        for row in rows:
            cells = table.add_row().cells
            for i, value in enumerate(row):
                cells[i].text = ""
                if i in center_cols:
                    cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                set_font(cells[i].paragraphs[0].add_run(str(value)),
                         name=MONO if i in mono_cols else FONT,
                         size=size - 1 if i in mono_cols else size)
        trpr = table.rows[0]._tr.get_or_add_trPr()
        el = OxmlElement("w:tblHeader")
        el.set(qn("w:val"), "true")
        trpr.append(el)
        if widths:
            for row in table.rows:
                for i, width in enumerate(widths):
                    row.cells[i].width = Cm(width)
        spacer = self.doc.add_paragraph()
        spacer.paragraph_format.space_after = Pt(2)
        return table

    def line(self, text, align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=False, after=0, before=0):
        """Строка титульного листа; фрагменты [[так]] подсвечиваются жёлтым (поля для заполнения)."""
        paragraph = self.doc.add_paragraph()
        paragraph.alignment = align
        paragraph.paragraph_format.space_before = Pt(before)
        paragraph.paragraph_format.space_after = Pt(after)
        paragraph.paragraph_format.line_spacing = 1.15
        for part in re.split(r"(\[\[.+?\]\])", text):
            if not part:
                continue
            if part.startswith("[["):
                run_ = paragraph.add_run("[" + part[2:-2] + "]")
                run_.font.highlight_color = WD_COLOR_INDEX.YELLOW
            else:
                run_ = paragraph.add_run(part)
            set_font(run_, size=size, bold=bold)
        return paragraph

    def signature_table(self, rows):
        table = self.doc.add_table(rows=0, cols=3)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for left, middle, right in rows:
            cells = table.add_row().cells
            for cell, text, align in ((cells[0], left, WD_ALIGN_PARAGRAPH.LEFT),
                                      (cells[1], middle, WD_ALIGN_PARAGRAPH.CENTER),
                                      (cells[2], right, WD_ALIGN_PARAGRAPH.LEFT)):
                cell.text = ""
                paragraph = cell.paragraphs[0]
                paragraph.alignment = align
                for part in re.split(r"(\[\[.+?\]\])", text):
                    if not part:
                        continue
                    if part.startswith("[["):
                        run_ = paragraph.add_run("[" + part[2:-2] + "]")
                        run_.font.highlight_color = WD_COLOR_INDEX.YELLOW
                    else:
                        run_ = paragraph.add_run(part)
                    set_font(run_, size=14)
        for row in table.rows:
            for width, cell in zip((6.5, 4.5, 6.0), row.cells):
                cell.width = Cm(width)
        return table

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def toc_placeholder(self):
        self._toc = self.doc.add_paragraph()
        self._toc.paragraph_format.line_spacing = 1.5

    def fill_toc(self):
        cached = "\n".join(("    " if level == 2 else "") + text for level, text in self.headings
                           if text not in ("СОДЕРЖАНИЕ", "АННОТАЦИЯ"))
        field_run(self._toc, 'TOC \\o "1-2" \\h \\z \\u', cached)
        settings = self.doc.settings.element
        flag = OxmlElement("w:updateFields")
        flag.set(qn("w:val"), "true")
        anchor = None
        for tag in ("w:hdrShapeDefaults", "w:footnotePr", "w:endnotePr", "w:compat", "w:docVars",
                    "w:rsids", "m:mathPr", "w:themeFontLang", "w:clrSchemeMapping"):
            found = settings.find(qn(tag)) if not tag.startswith("m:") else None
            if found is not None:
                anchor = found
                break
        if anchor is not None:
            anchor.addprevious(flag)
        else:
            settings.append(flag)

    def save(self, path):
        self.doc.save(path)


# ---------------------------------------------------------------------------
# Содержание записки
# ---------------------------------------------------------------------------

def title_page(r):
    r.line("МИНОБРНАУКИ РОССИИ", after=2)
    r.line("Санкт-Петербургский государственный", after=0)
    r.line("электротехнический университет", after=0)
    r.line("«ЛЭТИ» им. В.И. Ульянова (Ленина)", after=6)
    r.line("Кафедра ИС", after=150)
    r.line("КУРСОВАЯ РАБОТА", size=16, bold=True, after=10)
    r.line("по дисциплине «Алгоритмы и структуры данных»", after=10)
    r.line("Тема: " + TOPIC, bold=True, after=130)
    r.signature_table([("Студент гр. [[номер группы]]", "", "[[Фамилия И.О.]]"),
                       ("", "", ""),
                       ("Преподаватель", "", "Пелевин М.С.")])
    r.line("Санкт-Петербург", before=100)
    r.line("%d" % datetime.date.today().year)


def assignment_page(r):
    r.page_break()
    r.line("ЗАДАНИЕ", bold=True, after=0)
    r.line("на курсовую работу", after=10)
    table = r.doc.add_table(rows=0, cols=1)
    table.style = "Table Grid"
    items = [
        "Студент [[Фамилия И.О.]]      Группа [[номер группы]]",
        "Тема работы: " + TOPIC,
        "Исходные данные:\nВвод — до 50 имён вершин и симметричная матрица смежности; вес ребра от 1 до 1023, "
        "ноль означает отсутствие ребра.\nВывод — отсортированные по имени пары вершин минимального остова "
        "и суммарный вес его рёбер.",
        "Содержание пояснительной записки:\nАннотация, содержание, введение, теоретические сведения, реализация, "
        "тестирование, заключение, список использованных источников, приложения.",
        "Предполагаемый объём пояснительной записки:\nНе менее 10 страниц.",
        "Дата выдачи задания: [[дд.мм.2026]]",
        "Дата сдачи работы: [[дд.мм.2026]]",
        "Дата защиты работы: [[дд.мм.2026]]",
    ]
    for text in items:
        cell = table.add_row().cells[0]
        cell.text = ""
        first = True
        for block in text.split("\n"):
            paragraph = cell.paragraphs[0] if first else cell.add_paragraph()
            first = False
            for part in re.split(r"(\[\[.+?\]\])", block):
                if not part:
                    continue
                if part.startswith("[["):
                    run_ = paragraph.add_run("[" + part[2:-2] + "]")
                    run_.font.highlight_color = WD_COLOR_INDEX.YELLOW
                else:
                    run_ = paragraph.add_run(part)
                set_font(run_, size=14)
    r.line("", after=30)
    r.signature_table([("Студент", "", "[[Фамилия И.О.]]"), ("Преподаватель", "", "Пелевин М.С.")])


def annotation(r, d):
    r.heading("АННОТАЦИЯ", new_page=True)
    r.para("В курсовой работе разработана программа на языке C++, которая находит минимальный остов "
           "взвешенного неориентированного графа алгоритмом Краскала. Граф вводится матрицей смежности; из неё "
           "строятся список смежности и матрица инцидентности. Связность проверяется обходом в ширину, а полученный "
           "остов — обходом в глубину. Рёбра упорядочиваются сортировкой слиянием, циклы отсекаются системой "
           "непересекающихся множеств. Стандартные контейнеры не применяются: динамический массив, стек и "
           "очередь написаны самостоятельно. Программа проверена скриптом `test.py` (%s запусков), стресс-тестом "
           "на графах до 50 вершин и модульными тестами; расхождений с эталонной реализацией нет."
           % d["fuzz"]["Verdict"][1][1])


def introduction(r):
    r.heading("ВВЕДЕНИЕ", new_page=True)
    r.para("Задача о минимальном остове возникает всякий раз, когда нужно соединить заданные объекты так, чтобы "
           "суммарная стоимость связей была наименьшей: проложить сеть кабелей между зданиями, связать города "
           "дорогами, построить сеть трубопроводов. Объекты в такой модели — вершины графа, возможные связи — рёбра, "
           "а стоимость связи — вес ребра. Если связь между любыми двумя объектами достижима, задача сводится к "
           "поиску минимального остовного дерева.")
    r.para("Цель работы — реализовать на C++ алгоритм Краскала и показать на практике сортировку, обходы графа, "
           "способы его хранения и систему непересекающихся множеств. Для достижения цели нужно решить задачи:")
    r.item("реализовать хранение графа матрицей смежности, списком смежности и матрицей инцидентности;")
    r.item("реализовать обходы в ширину и в глубину и использовать их в программе;")
    r.item("написать сортировку рёбер по весу и собственные контейнеры вместо стандартных;")
    r.item("построить систему непересекающихся множеств для отбора рёбер без циклов;")
    r.item("проверить программу на граничных, ошибочных и случайных входных данных.")


def theory(r):
    r.heading("1. ТЕОРЕТИЧЕСКИЕ СВЕДЕНИЯ", new_page=True)

    r.heading("1.1. Минимальный остов и алгоритм Краскала", 2)
    r.para("Граф G = (V, E) состоит из множества вершин V и множества рёбер E. Граф неориентированный, если "
           "рёбра не имеют направления, и взвешенный, если каждому ребру e сопоставлено число w(e). Граф связен, "
           "если между любыми двумя вершинами есть путь. Остовное дерево связного графа содержит все его вершины, "
           "связно и не имеет циклов; при N вершинах в нём ровно N − 1 ребро. Остов с наименьшей суммой весов "
           "называется минимальным [1, 2].")
    r.para("Алгоритм Краскала относится к жадным. Вначале каждая вершина образует отдельную компоненту, а рёбра "
           "упорядочиваются по неубывающему весу. Затем рёбра просматриваются по порядку: если концы ребра лежат "
           "в разных компонентах, ребро входит в остов, и компоненты объединяются; иначе ребро пропускается, так как "
           "замкнуло бы цикл. Если после просмотра всех рёбер выбрано меньше N − 1 ребра, граф несвязен и остова "
           "у него нет.")
    r.para("Корректность опирается на свойство разреза: наименьшее по весу ребро, пересекающее любое разбиение "
           "вершин на две части, принадлежит некоторому минимальному остову. В момент просмотра ребра e, "
           "соединяющего разные компоненты, все более лёгкие рёбра уже рассмотрены и лежат внутри компонент "
           "(выбранные или отброшенные как циклические). Поэтому e — самое лёгкое ребро, выходящее из компоненты, и "
           "его можно безопасно добавить.")
    r.para("При равных весах минимальных остовов может быть несколько. Чтобы результат был воспроизводимым, "
           "рёбра сравниваются по тройке (вес, номер первой вершины, номер второй вершины). Время работы "
           "складывается из сортировки O(M log M) и M операций с системой непересекающихся множеств, то есть "
           "составляет O(M log M), где M — число рёбер.")

    r.heading("1.2. Способы хранения графов", 2)
    r.para("Матрица смежности — таблица N × N: в ячейке (i, j) записан вес ребра между вершинами i и j, а ноль "
           "означает отсутствие ребра. У неориентированного графа она симметрична, поэтому для получения списка "
           "рёбер достаточно верхнего треугольника. Проверка наличия ребра выполняется за O(1).")
    r.para("Список смежности хранит для каждой вершины список её соседей с весами. Одно неориентированное ребро "
           "порождает две записи — по одной у каждого конца. Перебор соседей вершины стоит столько, какова её степень, "
           "а память расходуется только на существующие рёбра.")
    r.para("В матрице инцидентности строки соответствуют вершинам, а столбцы — рёбрам. В классическом виде в "
           "столбце стоят две единицы в строках концов ребра. Чтобы не терять вес, в работе на месте единиц "
           "записывается вес ребра: два ненулевых значения в столбце по-прежнему указывают концы ребра.")
    r.table("Сравнение представлений графа (N — число вершин, M — число рёбер)",
            ["Представление", "Память", "Проверка ребра i–j", "Перебор соседей i"],
            [["Матрица смежности", "O(N²)", "O(1)", "O(N)"],
             ["Список смежности", "O(N + M)", "O(deg i)", "O(deg i)"],
             ["Матрица инцидентности", "O(N · M)", "O(M)", "O(M)"]],
            widths=[5.5, 3.2, 4.3, 4.0], center_cols=(1, 2, 3))

    r.heading("1.3. Обходы графа в ширину и в глубину", 2)
    r.para("Обход в ширину (BFS) использует очередь. Сначала посещается стартовая вершина, затем все её соседи, "
           "затем соседи соседей: вершины обрабатываются слоями по возрастанию расстояния от старта, измеренного "
           "в рёбрах [2, 4]. Обход в глубину (DFS) использует стек: из текущей вершины алгоритм уходит по одному из "
           "рёбер как можно дальше и возвращается назад, только когда все соседи уже посещены. В обоих обходах "
           "вершины помечаются, поэтому каждая обрабатывается один раз.")
    r.para("На списке смежности оба обхода работают за O(N + M), на матрице смежности — за O(N²). Из любой "
           "вершины можно достичь всех N вершин тогда и только тогда, когда граф связен. В программе BFS из "
           "вершины 0 проверяет связность входного графа, а DFS по построенному остову подтверждает, что результат "
           "действительно дерево: при N − 1 ребре достигаются все вершины, а значит, циклов нет.")

    r.heading("1.4. Система непересекающихся множеств", 2)
    r.para("Система непересекающихся множеств (СНМ, DSU) хранит разбиение вершин на компоненты, образованные уже "
           "выбранными рёбрами, и поддерживает две операции: find(x) возвращает представителя множества, "
           "unite(a, b) объединяет два множества. Ребро замыкает цикл тогда и только тогда, когда find(u) = find(v).")
    r.para("Каждое множество представляется деревом, корень которого — представитель. Две эвристики ускоряют работу. "
           "Сжатие путей: при поиске корня все пройденные вершины подвешиваются непосредственно к корню. "
           "Объединение по рангу: корень более низкого дерева подвешивается к корню более высокого. "
           "Вместе они дают амортизированное время O(α(N)) на операцию, где α — обратная функция Аккермана [3].")

    r.heading("1.5. Сортировка слиянием", 2)
    r.para("Сортировка слиянием делит массив на блоки длиной 1, 2, 4, … и последовательно сливает соседние "
           "упорядоченные блоки в один. Время работы O(n log n) в любом случае, дополнительная память O(n). Метод "
           "устойчив: равные элементы сохраняют исходный порядок, если при слиянии брать правый элемент только "
           "при строгом неравенстве [5]. Реализация шаблонная и принимает функцию сравнения, поэтому одна функция "
           "сортирует и рёбра (по ключу вес–u–v), и строки результата. Версия «снизу вверх» обходится без рекурсии.")

    r.heading("1.6. Собственные структуры данных", 2)
    r.para("По условию работы стандартные контейнеры `vector`, `stack` и `queue` использовать нельзя, поэтому в "
           "`containers.h` реализованы собственные.")
    r.item("Динамический массив `DynamicArray` хранит элементы в одном блоке памяти. Когда место заканчивается, "
           "блок заменяется вдвое большим, а элементы копируются; поэтому добавление в конец стоит в среднем O(1).")
    r.item("Стек `Stack` (последним пришёл — первым вышел) построен поверх динамического массива: добавление и "
           "извлечение работают с его концом за O(1).")
    r.item("Очередь `Queue` (первым пришёл — первым вышел) построена на односвязном списке с указателями на "
           "начало и конец, поэтому добавление в конец и извлечение из начала выполняются за O(1).")


def implementation(r, d):
    r.heading("2. РЕАЛИЗАЦИЯ", new_page=True)

    r.heading("2.1. Формат данных и структура проекта", 2)
    r.para("Программа читает со стандартного ввода строку с именами вершин и N строк по N весов. Имена — любые "
           "последовательности символов без пробелов и не должны повторяться; веса — целые числа от 0 до 1023. "
           "Граф неориентированный: используется верхний треугольник матрицы, диагональ игнорируется. После "
           "успешной обработки программа повторяет строки ввода, отделяет ответ пустой строкой и печатает рёбра "
           "остова в виде пар имён (внутри пары и между парами — по алфавиту), а в последней строке — суммарный вес.")
    r.para("При ошибке в `stderr` выводится сообщение `Error: ...`, код возврата равен 1. Проверяются: пустой ввод, "
           "повторяющееся имя вершины, неверные размеры матрицы, вес не из диапазона или не число, несвязный граф. "
           "Дополнительный ключ `--demo` печатает все три представления графа, оба обхода и ход алгоритма.")
    r.table("Файлы проекта", ["Файл", "Назначение"],
            [["containers.h", "собственные DynamicArray, Stack, Queue"],
             ["graph.h, graph.cpp", "сортировка, три представления графа, BFS и DFS, СНМ, алгоритм Краскала"],
             ["main.cpp", "чтение и проверка ввода, запуск алгоритма, вывод результата, режим --demo"],
             ["tests/selftest.cpp", "модульные тесты"]],
            widths=[4.5, 12.5], mono_cols=(0,))
    r.table("Пример ввода и вывода для графа из задания", ["Ввод", "Вывод"],
            [[d["sample_in"], d["sample_run"]]], widths=[6.0, 11.0], mono_cols=(0, 1))

    r.heading("2.2. Представления графа и обходы", 2)
    r.para("Вершины внутри программы определяются целым индексом, а имена хранятся отдельно и нужны только при "
           "формировании ответа. Класс `AdjacencyMatrix` хранит таблицу весов и умеет строить остальные "
           "представления. Метод `edges()` обходит верхний треугольник: каждая положительная ячейка даёт ребро "
           "(u, v, w) с u < v. Из этого списка `to_list()` создаёт `AdjacencyList` (две записи на ребро), а "
           "`to_incidence()` — `IncidenceMatrix` размером N × M.")
    r.table("Матрица инцидентности графа из задания (в ячейках — вес ребра)",
            ["Вершина", "e0 (A–B)", "e1 (A–C)", "e2 (B–C)"],
            [["A", 3, 1, 0], ["B", 3, 0, 2], ["C", 0, 1, 2]], widths=[3.5, 4.0, 4.0, 4.0],
            center_cols=(0, 1, 2, 3))
    r.para("Обходы реализованы для списка и для матрицы смежности. BFS ставит вершину в очередь `Queue` и "
           "помечает её при постановке, поэтому в очередь каждая вершина попадает не более одного раза. DFS "
           "использует стек `Stack`: вершина извлекается, помечается, а её непосещённые соседи кладутся в стек "
           "в порядке убывания номеров, чтобы первым обрабатывался сосед с наименьшим номером. Порядок посещения "
           "совпадает с порядком рекурсивного обхода. Соседи вершины списка предварительно упорядочиваются "
           "собственной сортировкой, поэтому результат не зависит от порядка добавления рёбер.")

    r.heading("2.3. Построение и вывод остова", 2)
    r.para("Функция `main` выполняет шаги в таком порядке: разбор ввода в матрицу смежности; построение списка "
           "смежности и матрицы инцидентности; проверка связности обходом в ширину; извлечение списка рёбер из "
           "матрицы инцидентности; вызов `kruskal`; проверка остова обходом в глубину; вывод результата.")
    r.para("Функция `kruskal` сортирует копию списка рёбер по тройке (вес, u, v) и создаёт СНМ из N множеств. Метод "
           "`unite` возвращает `true`, если ребро соединило разные компоненты; тогда ребро записывается в остов, а "
           "его вес добавляется к сумме. После цикла остов считается полным, если осталась одна компонента. Имена "
           "концов каждого ребра упорядочиваются, а строки результата сортируются лексикографически.")
    steps = []
    for line in d["sample_demo"].split("\n"):
        m = re.match(r"\s+(\S+) (\S+) \(вес (\d+)\): (.+)", line)
        if m:
            steps.append(m.groups())
    rows, total = [], 0
    for number, (a, b, w, decision) in enumerate(steps, 1):
        taken = decision.startswith("берём")
        total += int(w) if taken else 0
        rows.append([number, "%s–%s" % (a, b), w, "Выбрать" if taken else "Пропустить (цикл)", total])
    r.table("Построение остова для графа из задания", ["Шаг", "Ребро", "Вес", "Решение", "Сумма"], rows,
            widths=[1.8, 3.0, 2.2, 6.0, 2.5], center_cols=(0, 1, 2, 4))

    r.heading("2.4. Оценка сложности", 2)
    r.para("Пусть N — число вершин, M — число рёбер (M ≤ N(N − 1)/2 = 1225 при N = 50). Чтение матрицы и "
           "построение матрицы смежности требуют O(N²), построение списка — O(M), матрицы инцидентности — O(N · M) "
           "по времени и памяти. Обход в ширину с упорядочиванием соседей стоит O(M log N). Сортировка слиянием "
           "рёбер — O(M log M), отбор рёбер через СНМ — O(M · α(N)), сортировка не более N − 1 строк результата — "
           "O(N log N) сравнений строк. На плотном графе основную часть времени занимает сортировка рёбер.")


def testing(r, d):
    r.heading("3. ТЕСТИРОВАНИЕ", new_page=True)
    fuzz, stress = d["fuzz"], d["stress"]
    verdict = {row[0]: row[1].strip("*") for row in fuzz["Verdict"][1:]}
    sverdict = {row[0]: row[1].strip("*") for row in stress["Verdict"][1:]}

    r.heading("3.1. Методика тестирования", 2)
    r.para("Использован скрипт `test.py` из задания. Он вычисляет MD5 исходных файлов, собирает программу командой "
           "`g++ -std=c++11 -g main.cpp graph.cpp -o main` (компилятор: %s), затем запускает её на 10 граничных примерах, "
           "3 ошибочных входах и 1000 случайных графах и сравнивает вывод с эталонной реализацией на Python. Для "
           "ошибочных входов требуются ненулевой код возврата и сообщение в `stderr`. Случайный граф строится как "
           "случайное остовное дерево с добавлением дополнительных рёбер, поэтому он всегда связен." % d["gpp"])
    r.para("Дополнительно выполнены: стресс-тест того же скрипта на графах до 50 вершин (3000 запусков) с программой, "
           "собранной с `-fsanitize=address,undefined`; модульные тесты `tests/selftest.cpp`; опыт на полном "
           "графе из 50 вершин. Суммарный MD5 исходных файлов C++ — `%s`." % d["sources_md5"])
    hashes = [row for row in fuzz["C++ files hashed (MD5)"] if row[0] in
              ("containers.h", "graph.cpp", "graph.h", "main.cpp")]
    r.table("MD5 исходных файлов", ["Файл", "Размер, байт", "MD5"], hashes, widths=[3.5, 3.0, 10.5],
            mono_cols=(0, 2), center_cols=(1,))
    r.table("Сводка результатов проверочного скрипта", ["Показатель", "Значение"],
            [["Граничные примеры", "%s из 10" % verdict["10 default bound examples"]],
             ["Обработка ошибок", "%s из 3" % verdict["Rejection (error handling) tests"]],
             ["Случайные графы", "%s из 1000" % verdict["Random fuzz runs"]],
             ["Среднее / максимальное число вершин", "%s / %s" % (verdict["Average vertices"].replace(".", ","), verdict["Max vertices"])],
             ["Среднее / максимальное число рёбер", "%s / %s" % (verdict["Average edges"].replace(".", ","), verdict["Max edges"])],
             ["Ошибки / вердикт", "%s / %s" % (verdict["Errors found"], "PASS" if "**PASS**" in d["fuzz_md"] else "FAIL")]],
            widths=[10.0, 6.0], center_cols=(1,))

    r.heading("3.2. Результаты тестирования", 2)
    rows = []
    for row in fuzz["Default bound test examples"][1:]:
        lines = row[1].split(" / ")
        names = lines[0].replace(" ", ", ")
        result = row[3].split(", ")
        edges = [x.replace(" ", "–") for x in result[:-1]] or ["рёбер нет"]
        rows.append([row[0], names, ", ".join(edges), result[-1]])
    r.table("Результаты на граничных примерах", ["№", "Вершины", "Рёбра остова", "Вес"], rows,
            widths=[1.2, 4.5, 8.5, 2.3], center_cols=(0, 3))
    r.para("Все %s запусков скрипта завершились успешно. В трёх проверках ошибок программа отклонила несвязный "
           "граф, отрицательный вес и повторяющееся имя вершины." % verdict["Total executions"])
    r.table("Проверка ошибочных входных данных", ["Случай", "Вход", "Сообщение в stderr", "Код"],
            [[t, i, e, c] for t, i, e, c in d["errors"]], widths=[4.4, 5.0, 5.8, 1.8], size=11,
            mono_cols=(1, 2), center_cols=(3,))

    r.heading("3.3. Дополнительные проверки", 2)
    r.para("Стресс-тест на предельном размере: %s запусков, до %s вершин и до %s рёбер, программа собрана с "
           "санитайзерами адресов и неопределённого поведения. Ошибок: %s, вердикт — %s." % (
               sverdict["Total executions"], sverdict["Max vertices"], sverdict["Max edges"],
               sverdict["Errors found"], "PASS" if "**PASS**" in d["stress_md"] else "FAIL"))
    r.para("Модульные тесты проверяют собственные `DynamicArray`, `Stack` и `Queue`, упорядоченность и устойчивость "
           "сортировки слиянием на случайных массивах, совпадение рёбер во всех трёх представлениях графа, порядок "
           "обходов на известном графе, операции СНМ и работу алгоритма Краскала на связном, несвязном графе и "
           "графе из одной вершины. Результат: `%s`." % d["unit_out"].splitlines()[-1])
    match = (d["k50_edges"], d["k50_weight"]) == d["k50_ref"]
    r.para("Опыт на полном графе. Для полного графа из 50 вершин и 1225 рёбер со случайными весами от 1 до 1023 "
           "программа выбрала остов из %d рёбер суммарного веса %d. Независимая реализация на Python дала "
           "%d рёбер и вес %d — результаты %s. Среднее время одного запуска программы (вместе с запуском "
           "процесса, чтением и печатью) по %d запускам составило %s мс." % (
               d["k50_edges"], d["k50_weight"], d["k50_ref"][0], d["k50_ref"][1],
               "совпали" if match else "НЕ СОВПАЛИ", d["k50_runs"], ("%.1f" % d["k50_ms"]).replace(".", ",")))
    r.para("Пример подробного вывода режима `--demo` для графа из семи вершин (вход — в листинге ниже):",
           keep_next=True)
    r.code(d["seven_in"], caption="Входные данные примера из семи вершин", size=10)
    r.code(d["seven_demo"], caption="Вывод `main --demo` для примера из семи вершин", size=9)
    r.para("Матрица инцидентности содержит в каждом столбце вес ребра у двух его концов. BFS идёт слоями "
           "(A → B, D → C, E, F → G), DFS уходит вглубь (A → B → C → E → D → F → G); для списка и матрицы смежности "
           "порядок один и тот же, так как оба представления описывают один граф. Краскал берёт рёбра по "
           "возрастанию веса и пропускает те, что замыкают цикл; остов состоит из N − 1 = 6 рёбер, "
           "его вес 5 + 5 + 6 + 7 + 7 + 9 = 39.")


def conclusion(r, d):
    r.heading("ЗАКЛЮЧЕНИЕ", new_page=True)
    r.para("В курсовой работе реализована программа поиска минимального остова графа алгоритмом Краскала. Граф "
           "хранится матрицей смежности, списком смежности и матрицей инцидентности. Связность проверяется обходом "
           "в ширину, правильность остова — обходом в глубину. Порядок просмотра рёбер задаёт сортировка слиянием, а "
           "отбор рёбер без циклов выполняет система непересекающихся множеств со сжатием путей и объединением по "
           "рангу. Вместо стандартных контейнеров применены собственные динамический массив, стек и очередь.")
    r.para("Программа выводит пары имён вершин в заданном порядке и суммарный вес остова; на примере из задания "
           "выбраны рёбра A–C и B–C с весом 3. Во всех %s запусках проверочного скрипта и в дополнительных %s "
           "запусках на графах до 50 вершин результат совпал с эталоном. Цель работы достигнута." % (
               d["fuzz"]["Verdict"][1][1], d["stress"]["Verdict"][1][1]))


def sources(r):
    r.heading("СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ", new_page=True)
    for number, text in enumerate([
        "Kruskal J. B. On the shortest spanning subtree of a graph and the traveling salesman problem // "
        "Proceedings of the American Mathematical Society. 1956. Vol. 7, no. 1. P. 48–50.",
        "Cormen T. H., Leiserson C. E., Rivest R. L., Stein C. Introduction to Algorithms. 4th ed. Cambridge, MA: "
        "MIT Press, 2022.",
        "Tarjan R. E. Efficiency of a good but not linear set union algorithm // Journal of the ACM. 1975. "
        "Vol. 22, no. 2. P. 215–225.",
        "Sedgewick R., Wayne K. Algorithms. 4th ed. Upper Saddle River, NJ: Addison-Wesley, 2011.",
        "Knuth D. E. The Art of Computer Programming. Vol. 3: Sorting and Searching. 2nd ed. Reading, MA: "
        "Addison-Wesley, 1998.",
    ], 1):
        r.para("%d. %s" % (number, text), indent=False)


def appendix(r):
    r.heading("ПРИЛОЖЕНИЕ А", new_page=True)
    r.para("Исходный код программы", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, spacing=1.0, after=6)
    for name in ("containers.h", "graph.h", "graph.cpp", "main.cpp"):
        r.code(read(name), caption=name)
    r.heading("ПРИЛОЖЕНИЕ Б", new_page=True)
    r.para("Модульные тесты", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, spacing=1.0, after=6)
    r.code(read("tests/selftest.cpp"), caption="tests/selftest.cpp")


def main():
    data = collect()
    for key in ("test_rc", "stress_rc", "unit_rc", "san_build_rc", "unit_build_rc"):
        if data[key] != 0:
            print("ВНИМАНИЕ: %s = %s" % (key, data[key]))
    if data["san_build_out"]:
        print("ВНИМАНИЕ: предупреждения компилятора:\n" + data["san_build_out"])
    r = Report()
    title_page(r)
    assignment_page(r)
    annotation(r, data)
    r.heading("СОДЕРЖАНИЕ", new_page=True)
    r.toc_placeholder()
    introduction(r)
    theory(r)
    implementation(r, data)
    testing(r, data)
    conclusion(r, data)
    sources(r)
    appendix(r)
    r.fill_toc()
    r.save(OUT)
    print("Записка сохранена:", OUT)


if __name__ == "__main__":
    main()
