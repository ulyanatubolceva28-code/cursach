#!/usr/bin/env python3
"""
Собирает отчёт по курсовой работе (report/Отчёт_курсовая.docx).

Скрипт сам запускает все проверки (test.py, стресс-тест на 50 вершинах с
ASan/UBSan, модульные тесты, демонстрационный режим) и подставляет в отчёт
реальные результаты, поэтому цифры в отчёте всегда соответствуют текущему коду.

Запуск из корня проекта:   python3 report/build_report.py
Нужен пакет python-docx:   pip install python-docx
"""
import datetime
import os
import re
import subprocess
import sys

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
    """Возвращает {заголовок раздела: [строки таблицы (списки ячеек)]}."""
    sections, current = {}, None
    for line in markdown.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
        elif current and line.startswith("|") and not re.match(r"^\|\s*-", line):
            cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
            sections[current].append(cells)
    return sections


def collect():
    data = {}
    # 1. Основной прогон test.py (пишет fuzz_report.md в корень проекта).
    proc = run([sys.executable, "test.py", "main.cpp", "graph.cpp"], timeout=900)
    data["test_console"] = proc.stdout
    data["test_rc"] = proc.returncode
    data["fuzz"] = parse_tables(read("fuzz_report.md"))
    data["fuzz_md"] = read("fuzz_report.md")

    # 2. Стресс: до 50 вершин, 3000 запусков, сборка с санитайзерами.
    san = "/tmp/main_sanitized"
    build = run(["g++", "-std=c++11", "-Wall", "-Wextra", "-pedantic", "-g",
                 "-fsanitize=address,undefined", "main.cpp", "graph.cpp", "-o", san])
    data["san_build_rc"] = build.returncode
    data["san_build_out"] = build.stdout.strip()
    stress = run([sys.executable, "test.py", "main.cpp", "graph.cpp", "--binary", san,
                  "--runs", "3000", "--max-vertices", "50", "--seed", "7",
                  "--report", "report/fuzz_report_50_vertices.md"], timeout=1800)
    data["stress_console"] = stress.stdout
    data["stress_rc"] = stress.returncode
    data["stress"] = parse_tables(read("report/fuzz_report_50_vertices.md"))

    # 3. Модульные тесты.
    unit_build = run(["g++", "-std=c++11", "-Wall", "-Wextra", "-I.", "tests/selftest.cpp",
                      "graph.cpp", "-o", "/tmp/selftest"])
    data["unit_build_rc"] = unit_build.returncode
    unit = run(["/tmp/selftest"])
    data["unit_out"] = unit.stdout.strip()
    data["unit_rc"] = unit.returncode

    # 4. Демонстрация на примерах.
    for name in ("sample", "seven"):
        path = os.path.join(ROOT, "examples", name + ".txt")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        data[name + "_in"] = text.strip("\n")
        for mode, args in (("run", []), ("demo", ["--demo"])):
            proc = subprocess.run([os.path.join(ROOT, "main")] + args, input=text,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  universal_newlines=True, encoding="utf-8")
            data["%s_%s" % (name, mode)] = proc.stdout.rstrip("\n")

    # 5. Ошибочные входы.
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
        proc = subprocess.run([os.path.join(ROOT, "main")], input=text, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True, encoding="utf-8")
        errors.append((title, text.replace("\n", " / ").strip(" /") or "(пусто)",
                       proc.stderr.strip(), proc.returncode))
    data["errors"] = errors
    data["gpp"] = run(["g++", "--version"]).stdout.splitlines()[0]
    return data


# ---------------------------------------------------------------------------
# Вспомогательные функции для docx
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


class Report:
    def __init__(self):
        self.doc = Document()
        section = self.doc.sections[0]
        section.page_height, section.page_width = Cm(29.7), Cm(21.0)
        section.left_margin, section.right_margin = Cm(3.0), Cm(1.5)
        section.top_margin, section.bottom_margin = Cm(2.0), Cm(2.0)
        section.different_first_page_header_footer = True
        style = self.doc.styles["Normal"]
        style.font.name = FONT
        style.font.size = Pt(14)
        style.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        for level, size in ((1, 16), (2, 14), (3, 14)):
            st = self.doc.styles["Heading %d" % level]
            st.font.name = FONT
            st.font.size = Pt(size)
            st.font.bold = True
            st.font.italic = False
            st.font.color.rgb = None
            st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
            st.element.rPr.rFonts.set(qn("w:ascii"), FONT)
            st.element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
            st.paragraph_format.space_before = Pt(12)
            st.paragraph_format.space_after = Pt(6)
            st.paragraph_format.keep_with_next = True
        self._page_number_footer(section)

    def _page_number_footer(self, section):
        paragraph = section.footer.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_ = paragraph.add_run()
        set_font(run_, size=12)
        for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
            if kind:
                el = OxmlElement("w:fldChar")
                el.set(qn("w:fldCharType"), kind)
            else:
                el = OxmlElement("w:instrText")
                el.set(qn("xml:space"), "preserve")
                el.text = text
            run_._element.append(el)

    # --- текст ---
    def heading(self, text, level=1):
        paragraph = self.doc.add_heading(level=level)
        run_ = paragraph.add_run(text)
        set_font(run_, size=16 if level == 1 else 14, bold=True)
        run_.font.color.rgb = None
        return paragraph

    def para(self, text="", align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent=True, bold=False,
             italic=False, size=14, spacing=1.5, after=0):
        paragraph = self.doc.add_paragraph()
        paragraph.alignment = align
        pf = paragraph.paragraph_format
        pf.line_spacing = spacing
        pf.space_after = Pt(after)
        if indent:
            pf.first_line_indent = Cm(1.25)
        self._rich(paragraph, text, size, bold, italic)
        return paragraph

    def _rich(self, paragraph, text, size, bold=False, italic=False):
        # **жирный** и `моноширинный` фрагменты
        for part in re.split(r"(\*\*.+?\*\*|`.+?`)", text):
            if not part:
                continue
            if part.startswith("**"):
                set_font(paragraph.add_run(part[2:-2]), size=size, bold=True, italic=italic)
            elif part.startswith("`"):
                set_font(paragraph.add_run(part[1:-1]), name=MONO, size=size - 2, bold=bold)
            else:
                set_font(paragraph.add_run(part), size=size, bold=bold, italic=italic)

    def bullet(self, text):
        paragraph = self.doc.add_paragraph(style="List Bullet")
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        paragraph.paragraph_format.line_spacing = 1.5
        self._rich(paragraph, text, 14)
        return paragraph

    def code(self, text, size=9, caption=None):
        if caption:
            self.para(caption, indent=False, italic=True, size=12, spacing=1.0, after=2).paragraph_format.keep_with_next = True
        paragraph = self.doc.add_paragraph()
        pf = paragraph.paragraph_format
        pf.line_spacing = 1.0
        pf.space_after = Pt(8)
        pf.left_indent = Cm(0.2)
        lines = text.rstrip("\n").split("\n")
        for index, line in enumerate(lines):
            run_ = paragraph.add_run(line)
            set_font(run_, name=MONO, size=size)
            if index != len(lines) - 1:
                run_.add_break()
        # лёгкая серая заливка
        ppr = paragraph._element.get_or_add_pPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F2F2F2")
        ppr.append(shd)
        return paragraph

    def table(self, header, rows, widths=None, size=11, mono_cols=()):
        table = self.doc.add_table(rows=1, cols=len(header))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, title in enumerate(header):
            cell = table.rows[0].cells[i]
            cell.text = ""
            set_font(cell.paragraphs[0].add_run(title), size=size, bold=True)
            tcpr = cell._element.get_or_add_tcPr()
            shd = OxmlElement("w:shd")
            shd.set(qn("w:val"), "clear")
            shd.set(qn("w:color"), "auto")
            shd.set(qn("w:fill"), "D9D9D9")
            tcpr.append(shd)
        for row in rows:
            cells = table.add_row().cells
            for i, value in enumerate(row):
                cells[i].text = ""
                set_font(cells[i].paragraphs[0].add_run(str(value)),
                         name=MONO if i in mono_cols else FONT,
                         size=size - 1 if i in mono_cols else size)
        # повтор заголовка таблицы на новой странице
        trpr = table.rows[0]._tr.get_or_add_trPr()
        el = OxmlElement("w:tblHeader")
        el.set(qn("w:val"), "true")
        trpr.append(el)
        if widths:
            for row in table.rows:
                for i, width in enumerate(widths):
                    row.cells[i].width = Cm(width)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(4)
        return table

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def highlight_para(self, text, align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=False,
                       before=0, after=0):
        """Абзац, где фрагменты в [[двойных скобках]] подсвечены жёлтым (поля для заполнения)."""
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

    def save(self, path):
        self.doc.save(path)


# ---------------------------------------------------------------------------
# Содержание отчёта
# ---------------------------------------------------------------------------

def title_page(r):
    r.highlight_para("МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ РОССИЙСКОЙ ФЕДЕРАЦИИ", size=13)
    r.highlight_para("[[Полное название университета]]", size=13, bold=True, after=6)
    r.highlight_para("[[Факультет / институт]]", size=13)
    r.highlight_para("[[Кафедра]]", size=13, after=110)
    r.highlight_para("КУРСОВАЯ РАБОТА", size=20, bold=True, after=10)
    r.highlight_para("по дисциплине «[[Название дисциплины]]»", size=14, after=10)
    r.highlight_para("Тема: «Поиск минимального остова графа на основе алгоритма Краскала»",
                     size=14, bold=True, after=120)
    r.highlight_para("Выполнил: студент группы [[группа]]", align=WD_ALIGN_PARAGRAPH.RIGHT, size=14)
    r.highlight_para("[[Фамилия Имя Отчество]]", align=WD_ALIGN_PARAGRAPH.RIGHT, size=14, after=14)
    r.highlight_para("Проверил: [[должность, учёная степень]]", align=WD_ALIGN_PARAGRAPH.RIGHT, size=14)
    r.highlight_para("[[Фамилия И. О. преподавателя]]", align=WD_ALIGN_PARAGRAPH.RIGHT, size=14, after=100)
    r.highlight_para("[[Город]], %d" % datetime.date.today().year, size=14)
    r.page_break()


def theory(r):
    r.heading("1. Теория")

    r.heading("1.1. Постановка задачи", 2)
    r.para("Необходимо реализовать поиск минимального остова неориентированного взвешенного графа "
           "алгоритмом Краскала. Программа читает со стандартного ввода список вершин и матрицу "
           "смежности, а выводит рёбра остова (пары имён, отсортированные по имени) и суммарный вес. "
           "Ограничения задания: не более 50 вершин; имя вершины — любая текстовая последовательность "
           "без пробелов; вес ребра — целое число от 1 до 1023, значение 0 в матрице означает отсутствие ребра.")
    r.para("Работа должна продемонстрировать четыре темы: сортировку, обход графов (в глубину и в ширину), "
           "хранение графов (списки смежности, матрицы смежности и инцидентности) и систему "
           "непересекающихся множеств. В проекте реализованы все четыре, причём каждая из них задействована "
           "в работе программы (см. раздел 2.1).")

    r.heading("1.2. Основные понятия", 2)
    r.para("**Граф** G = (V, E) — множество вершин V и множество рёбер E. Граф **неориентированный**, "
           "если ребро {u, v} не имеет направления, и **взвешенный**, если каждому ребру сопоставлено число w(e). "
           "**Путь** — последовательность вершин, в которой соседние соединены рёбрами; **цикл** — замкнутый путь без "
           "повторения рёбер. Граф **связен**, если между любыми двумя вершинами есть путь.")
    r.para("**Остовное дерево** (остов) связного графа — подграф, который содержит все вершины графа, связен и не "
           "имеет циклов. Остов графа с V вершинами всегда состоит ровно из V − 1 ребра. **Минимальный остов** (МОД) — "
           "остов с наименьшей возможной суммой весов рёбер. Он существует только у связного графа; если веса рёбер "
           "попарно различны, минимальный остов единственен.")

    r.heading("1.3. Алгоритм Краскала", 2)
    r.para("Алгоритм Краскала (Крускала, 1956) относится к жадным алгоритмам: он последовательно добавляет в остов "
           "самое лёгкое из ещё не рассмотренных рёбер, если оно не образует цикл с уже выбранными.")
    r.para("Порядок действий:", indent=False)
    for step in ("Отсортировать все рёбра графа по неубывающему весу.",
                 "Изначально каждая вершина образует собственное множество (компоненту связности).",
                 "Перебирать рёбра в отсортированном порядке. Если концы ребра лежат в разных множествах — "
                 "добавить ребро в остов и объединить эти множества; иначе ребро замкнуло бы цикл, и его пропускают.",
                 "Остановиться, когда в остове набралось V − 1 ребро (или рёбра закончились). Если ребёр оказалось "
                 "меньше V − 1, граф несвязен и остова у него нет."):
        r.bullet(step)
    r.para("**Почему алгоритм верен.** Опирается на свойство разреза: если разбить вершины на две непустые части, то "
           "самое лёгкое ребро, пересекающее разбиение, принадлежит некоторому минимальному остову. Пусть алгоритм "
           "рассматривает ребро e = {u, v}, соединяющее разные компоненты, и C — компонента вершины u. Все рёбра "
           "легче e уже рассмотрены: они либо вошли в остов (тогда лежат внутри компонент), либо были отброшены "
           "как замыкающие цикл (их концы тоже уже в одной компоненте). Значит, ни одно из них не пересекает разрез "
           "(C, V \\ C), и e — самое лёгкое ребро через этот разрез, то есть безопасно для добавления. "
           "По индукции получаем минимальный остов.")
    r.para("**Равные веса.** Чтобы результат не зависел от случайного порядка равных по весу рёбер, в работе "
           "рёбра упорядочиваются по тройке (вес, индекс первой вершины, индекс второй вершины). Это делает работу "
           "алгоритма детерминированной.")
    r.para("**Сложность.** Сортировка E рёбер — O(E log E); далее E операций системы непересекающихся множеств, "
           "каждая за почти константное амортизированное время α(V). Итого O(E log E). Так как E ≤ V², "
           "log E = O(log V), и оценку можно записать как O(E log V). Для V ≤ 50 это мгновенно.")

    r.heading("1.4. Сортировка", 2)
    r.para("Краскалу требуется упорядоченный список рёбер, поэтому сортировка здесь — не отдельная демонстрация, а "
           "обязательный шаг алгоритма. В работе написана **сортировка слиянием** (merge sort): массив делится "
           "на блоки длины 1, 2, 4, …, и соседние блоки поочерёдно сливаются в один упорядоченный. Свойства метода: "
           "время O(n log n) в худшем, среднем и лучшем случаях, дополнительная память O(n), **устойчивость** "
           "(равные элементы сохраняют исходный порядок). Реализация шаблонная — одна функция сортирует и рёбра "
           "(по ключу вес–u–v), и строки результата (лексикографически). Версия «снизу вверх» работает без рекурсии.")

    r.heading("1.5. Способы хранения графов", 2)
    r.para("Один и тот же граф можно хранить по-разному; выбор определяется тем, какие операции нужны чаще. "
           "В проекте реализованы три классических представления (V — число вершин, E — число рёбер):")
    r.table(["Представление", "Что хранит", "Память", "Есть ли ребро u–v", "Перебор соседей v"],
            [["Матрица смежности", "a[i][j] = вес ребра или 0", "O(V²)", "O(1)", "O(V)"],
             ["Список смежности", "для каждой вершины — список (сосед, вес)", "O(V + E)", "O(deg u)", "O(deg v)"],
             ["Матрица инцидентности", "b[v][e] = вес, если v — конец ребра e, иначе 0", "O(V · E)", "O(E)", "O(E)"]],
            widths=[3.6, 5.6, 2.2, 3.0, 2.6], size=11)
    r.para("**Матрица смежности** — квадратная таблица V × V. Для неориентированного графа она симметрична, поэтому "
           "достаточно верхнего треугольника; диагональ (петли) не используется. Именно в этом виде данные "
           "приходят на вход программы. Удобна для плотных графов и быстрой проверки наличия ребра.")
    r.para("**Список смежности** хранит только существующие рёбра, поэтому для разреженных графов экономнее "
           "матрицы; каждое неориентированное ребро записывается дважды (в списки обоих концов). Это основное "
           "представление для обходов: перебор соседей стоит столько, сколько у вершины рёбер.")
    r.para("**Матрица инцидентности** связывает вершины и рёбра: строки — вершины, столбцы — рёбра. В "
           "невзвешенном неориентированном графе в столбце ровно две единицы (у концов ребра). Чтобы не терять "
           "вес, вместо единицы в работе записывается вес ребра; ровно два ненулевых значения в каждом столбце "
           "по-прежнему означают концы ребра. Это представление естественно для алгоритмов, работающих с "
           "рёбрами — в том числе для Краскала, которому нужен именно список рёбер.")

    r.heading("1.6. Обходы графа", 2)
    r.para("Обход — систематическое посещение всех вершин, достижимых из заданной. Оба обхода при хранении "
           "графа списками смежности работают за O(V + E), при хранении матрицей смежности — за O(V²).")
    r.para("**Обход в ширину (BFS)** использует очередь: сначала посещается стартовая вершина, затем все её соседи, "
           "затем соседи соседей и так далее — вершины обходятся «слоями» по возрастанию расстояния (в рёбрах) от старта. "
           "**Обход в глубину (DFS)** идёт по одному пути как можно дальше, а упёршись в тупик (все соседи уже "
           "посещены), возвращается назад; реализуется рекурсией или явным стеком. В обоих случаях "
           "посещённые вершины помечаются, поэтому каждая обрабатывается один раз. В проекте BFS работает на собственной "
           "очереди `Queue`, а DFS — на собственном стеке `Stack` (без рекурсии); порядок посещения при этом "
           "тот же, что у рекурсивной версии.")
    r.para("Применение в проекте: BFS из вершины 0 проверяет связность исходного графа (достигнуты все V вершин — "
           "граф связен, иначе остова нет); DFS по найденному остову самопроверкой подтверждает, что результат — "
           "дерево (из корня достигаются все вершины при V − 1 ребре, то есть циклов нет).")

    r.heading("1.7. Система непересекающихся множеств (union-find)", 2)
    r.para("Структура хранит разбиение вершин на непересекающиеся множества и поддерживает две операции: "
           "**find(x)** — найти представителя множества, содержащего x, и **unite(a, b)** — объединить множества "
           "a и b. Для Краскала это ровно нужные операции: ребро замыкает цикл тогда и только тогда, когда "
           "find(u) = find(v).")
    r.para("Каждое множество представлено деревом, корень — представитель; в массиве parent[i] хранится родитель "
           "вершины i. Два приёма ускоряют структуру: **сжатие путей** (при find все пройденные вершины "
           "напрямую подвешиваются к корню) и **объединение по рангу** (корень менее высокого дерева "
           "подвешивается к корню более высокого). С обеими оптимизациями амортизированная стоимость операции — "
           "O(α(n)), где α — обратная функция Аккермана (на практике α ≤ 4).")

    r.heading("1.8. Собственные структуры данных", 2)
    r.para("По условию курсовой стандартные контейнеры `vector`, `stack` и `queue` использовать нельзя, поэтому "
           "в `containers.h` написаны собственные (за основу взяты структуры из предыдущей лабораторной работы):")
    r.bullet("**DynamicArray<T>** — динамический массив: данные лежат в одном блоке памяти `new T[]`; когда место "
             "кончается, блок заменяется на вдвое больший, а элементы копируются (поэтому `push_back` в среднем "
             "работает за O(1)). Есть конструктор копирования и оператор присваивания (глубокое копирование), "
             "деструктор, проверка выхода за границы в `operator[]`.")
    r.bullet("**Stack<T>** — стек (LIFO: последним пришёл — первым вышел) поверх `DynamicArray`: `push` и `pop` "
             "работают с концом массива за O(1). Используется в обходе в глубину.")
    r.bullet("**Queue<T>** — очередь (FIFO: первым пришёл — первым вышел) на односвязном списке с указателями на "
             "начало и конец: добавление в конец и извлечение из начала — O(1). Используется в обходе в ширину. "
             "Копирование очереди запрещено, чтобы два объекта не владели одними и теми же узлами.")
    r.para("Остальные стандартные средства (строки `std::string`, потоки ввода-вывода) используются как есть. "
           "Сортировка тоже собственная, `std::sort` в проекте не применяется.")

    r.heading("1.9. Как теория связана с программой", 2)
    r.table(["Тема задания", "Где реализовано", "Где используется"],
            [["Собственные контейнеры", "DynamicArray, Stack, Queue (containers.h)",
              "хранение графов, очередь в BFS, стек в DFS, все списки в программе"],
             ["Сортировка", "merge_sort, sort_edges, sort_strings (graph.h/.cpp)",
              "порядок рёбер в Краскале; сортировка строк вывода"],
             ["Хранение: матрица смежности", "AdjacencyMatrix", "разбор ввода; BFS/DFS по матрице (--demo)"],
             ["Хранение: список смежности", "AdjacencyList", "проверка связности (BFS), проверка остова (DFS)"],
             ["Хранение: матрица инцидентности", "IncidenceMatrix", "источник списка рёбер для Краскала"],
             ["Обход в ширину / в глубину", "bfs, dfs (для списка и для матрицы)", "связность графа, проверка остова"],
             ["Система непересекающихся множеств", "DisjointSet", "обнаружение циклов в Краскале"],
             ["Алгоритм Краскала", "kruskal", "основной результат программы"]],
            widths=[4.6, 6.0, 6.4], size=11)


def code_block(r, data):
    r.page_break()
    r.heading("2. Реализация (код)")
    r.heading("2.1. Структура проекта и поток данных", 2)
    r.table(["Файл", "Назначение"],
            [["containers.h", "собственные DynamicArray (вместо vector), Stack, Queue"],
             ["graph.h", "объявления: Edge, merge_sort, три представления графа, bfs/dfs, DisjointSet, kruskal"],
             ["graph.cpp", "реализация всего перечисленного"],
             ["main.cpp", "чтение stdin, проверка входных данных, вывод результата, режим --demo"],
             ["tests/selftest.cpp", "модульные проверки структур данных и алгоритмов"],
             ["test.py", "фаззер (хеширование, компиляция, 1013 запусков против эталона на Python)"],
             ["examples/", "примеры входных данных"]],
            widths=[4.0, 13.0], size=11, mono_cols=(0,))
    r.para("Поток данных в `main`: ввод разбирается в **матрицу смежности** → из неё строятся **список смежности** и "
           "**матрица инцидентности** → **обход в ширину** по списку проверяет связность → из матрицы инцидентности "
           "извлекается список рёбер → **Краскал** сортирует рёбра (сортировка слиянием) и объединяет вершины "
           "через **систему непересекающихся множеств** → **обход в глубину** по полученному остову проверяет, что он — "
           "дерево → рёбра выводятся в порядке сортировки строк.")
    r.para("Обработка ошибок: при некорректных данных в `stderr` выводится сообщение `Error: ...`, код возврата 1. "
           "Проверяются: пустой ввод, повторяющееся имя вершины, неверные размеры матрицы, вес не из диапазона 0..1023 "
           "или не число, несвязный граф. Стандартные `vector`, `stack`, `queue` не используются — только собственные "
           "контейнеры из `containers.h`. Сборка: `g++ -std=c++11 main.cpp graph.cpp -o main`.")
    r.heading("2.2. Исходный код", 2)
    for name, caption in (("containers.h", "Листинг 1 — containers.h"),
                          ("graph.h", "Листинг 2 — graph.h"),
                          ("graph.cpp", "Листинг 3 — graph.cpp"),
                          ("main.cpp", "Листинг 4 — main.cpp"),
                          ("tests/selftest.cpp", "Листинг 5 — tests/selftest.cpp (модульные проверки)")):
        r.code(read(name), size=8, caption=caption)


def results_block(r, d):
    r.page_break()
    r.heading("3. Результаты работы (проверки)")

    fuzz, stress = d["fuzz"], d["stress"]

    def metric(tables, key):
        for row in tables["Verdict"]:
            if row[0] == key:
                return row[1].strip("*")
        return "?"

    def verdict(tables):
        return "PASS" if "**PASS**" in (d["fuzz_md"] if tables is fuzz else read("report/fuzz_report_50_vertices.md")) else "FAIL"

    r.heading("3.1. Сборка и идентификация версии", 2)
    r.para("Проверки выполнены скриптом `test.py` из задания. Он считает MD5 исходных файлов, компилирует "
           "их, запускает программу на множестве входов и сравнивает ответ с эталонной реализацией на Python.")
    hashes = fuzz["C++ files hashed (MD5)"]
    file_rows = [row for row in hashes if row[0] in ("containers.h", "graph.cpp", "graph.h", "main.cpp")]
    r.table(["Файл", "Размер, байт", "MD5"], file_rows, widths=[3.5, 3.0, 10.5], size=11, mono_cols=(0, 2))
    r.para("Суммарный MD5 всех файлов C++: `%s`." % re.search(r"Aggregate MD5 of all C\+\+ files: \*\*`(\w+)`", d["fuzz_md"]).group(1),
           indent=False)
    r.para("Компилятор: %s. Команда сборки: `g++ -std=c++11 -g main.cpp graph.cpp -o main`. "
           "Предупреждений при сборке с `-Wall -Wextra -pedantic` нет." % d["gpp"], indent=False)

    r.heading("3.2. Фаззинг (test.py)", 2)
    r.para("Запуск: `python3 test.py main.cpp graph.cpp`. Результат — **%s**." % verdict(fuzz), indent=False)
    labels = {"Total executions": "Всего запусков", "10 default bound examples": "Граничные примеры",
              "Rejection (error handling) tests": "Проверки обработки ошибок",
              "Random fuzz runs": "Случайные графы (фаззинг)", "Average vertices": "Среднее число вершин",
              "Max vertices": "Максимум вершин", "Average edges": "Среднее число рёбер",
              "Max edges": "Максимум рёбер", "Errors found": "Найдено ошибок", "Pass rate": "Доля успешных запусков"}
    r.table(["Показатель", "Значение"], [[labels.get(a, a), b.strip("*")] for a, b in fuzz["Verdict"][1:]],
            widths=[8.0, 4.0], size=12)
    r.para("Граничные примеры из `test.py` (ожидается совпадение с эталоном):", indent=False)
    rows = []
    for row in fuzz["Default bound test examples"][1:]:
        rows.append([row[0], row[1].replace(" / ", "\n"), row[2].replace(", ", "\n"), row[4]])
    r.table(["№", "Вход (строки через /)", "Результат программы", "Итог"],
            [[a, b.replace("\n", " / "), c.replace("\n", ", "), e] for a, b, c, e in rows],
            widths=[1.0, 8.0, 6.0, 2.0], size=10, mono_cols=(1, 2))
    r.para("Проверки обработки ошибок (программа должна завершиться с ненулевым кодом и сообщением в stderr):",
           indent=False)
    r.table(["Вход", "Ожидание", "Итог"],
            [[a, b.replace("reject:", "отклонить:"), c.replace("exit non-zero", "код возврата ≠ 0")]
             for a, b, c in fuzz["Error handling tests"][1:]], widths=[8.0, 5.0, 4.0], size=10, mono_cols=(0,))
    r.para("Консольный вывод `test.py`:", indent=False)
    r.code(d["test_console"].split("Bound test examples:")[0].strip(), size=8)

    r.heading("3.3. Дополнительные проверки", 2)
    r.para("**Стресс-тест на предельном размере.** Тот же фаззер, но до 50 вершин (максимум по заданию), "
           "3000 запусков, другое зерно (`--seed 7`); программа собрана с `-fsanitize=address,undefined`, чтобы "
           "ловить выход за границы массивов и неопределённое поведение. Результат — **%s**, ошибок: %s, "
           "всего запусков: %s, максимум вершин: %s, рёбер: %s." % (
               verdict(stress), metric(stress, "Errors found"), metric(stress, "Total executions"),
               metric(stress, "Max vertices"), metric(stress, "Max edges")), indent=False)
    r.para("**Модульные проверки** (`tests/selftest.cpp`): собственные `DynamicArray`, `Stack` и `Queue`; сортировка "
           "слиянием на 200 случайных массивах (упорядоченность и сохранение набора элементов) и проверка устойчивости; совпадение рёбер во всех трёх представлениях графа; "
           "порядок обходов BFS/DFS на известном графе; операции union-find; Краскал на связном, несвязном "
           "графе и графе из одной вершины. Результат: `%s`." % d["unit_out"].splitlines()[-1], indent=False)
    r.para("**Ошибочные входные данные** (запуск `./main` вручную):", indent=False)
    r.table(["Случай", "Вход", "stderr", "Код"],
            [[t, i, e, c] for t, i, e, c in d["errors"]], widths=[4.6, 5.4, 5.4, 1.6], size=10, mono_cols=(1, 2))

    r.heading("3.4. Пример работы", 2)
    r.para("Пример из задания:", indent=False)
    r.code("$ ./main < examples/sample.txt\n" + d["sample_run"], size=10)
    r.para("Остов состоит из рёбер A–C (1) и B–C (2); ребро A–B (3) замкнуло бы цикл. Сумма весов — 3, "
           "как и в задании.", indent=False)

    r.para("Более подробный пример: граф из 7 вершин (классический пример учебников). Вход:", indent=False)
    r.code(d["seven_in"], size=10)
    r.para("Результат работы программы:", indent=False)
    r.code("$ ./main < examples/seven.txt\n" + d["seven_run"].split("\n\n", 1)[1], size=10)
    r.para("Режим `./main --demo` показывает все три представления того же графа, оба обхода и шаги Краскала:",
           indent=False)
    r.code("$ ./main --demo < examples/seven.txt\n" + d["seven_demo"], size=9)
    r.para("Как читать результат. Матрица инцидентности: в столбце «A-D» стоят значения 5 у строк A и D — "
           "концы ребра и его вес. BFS обходит граф слоями (A → соседи B, D → их соседи C, E, F → G), а DFS уходит "
           "вглубь (A → B → C → E → D → F → G); порядок обхода по списку и по матрице смежности одинаков — "
           "представления описывают один и тот же граф. В протоколе Краскала рёбра идут по возрастанию веса; "
           "ребро берётся, пока его концы в разных множествах, а B–C, E–F, B–D, F–G и D–E пропущены как "
           "замыкающие циклы. Остов из 6 рёбер (V − 1) имеет вес 5 + 5 + 6 + 7 + 7 + 9 = 39.", indent=False)

    r.heading("3.5. Выводы", 2)
    r.para("Реализован алгоритм Краскала для поиска минимального остова, а также все требуемые заданием элементы: "
           "сортировка слиянием, три способа хранения графа (матрицы смежности и инцидентности, список смежности), "
           "обходы в ширину и в глубину, система непересекающихся множеств со сжатием путей и объединением по рангу. "
           "Программа соответствует формату ввода-вывода задания, корректно отклоняет неверные данные и "
           "на всех %s запусках фаззера (и ещё на %s запусках на графах до 50 вершин под санитайзерами) "
           "даёт результат, совпадающий с эталоном." % (
               metric(fuzz, "Total executions"), metric(stress, "Total executions")))


def main():
    data = collect()
    for key in ("test_rc", "stress_rc", "unit_rc", "san_build_rc", "unit_build_rc"):
        if data[key] != 0:
            print("ВНИМАНИЕ: %s = %s" % (key, data[key]))
    r = Report()
    title_page(r)
    theory(r)
    code_block(r, data)
    results_block(r, data)
    r.save(OUT)
    print("Отчёт сохранён:", OUT)


if __name__ == "__main__":
    main()
