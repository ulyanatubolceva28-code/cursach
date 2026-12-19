# Курсовая работа: минимальный остов (алгоритм Краскала)

Задание — в `task.txt`. Описание фаззера `test.py` — в `TESTING.md`.

## Сборка и запуск

```bash
g++ -std=c++11 main.cpp graph.cpp -o main
./main < examples/sample.txt          # результат по заданию
./main --demo < examples/seven.txt    # три представления графа, BFS/DFS, шаги Краскала
```

## Проверки

```bash
python3 test.py main.cpp graph.cpp    # хеши, сборка, 1013 запусков против эталона -> fuzz_report.md
g++ -std=c++11 -I. tests/selftest.cpp graph.cpp -o selftest && ./selftest   # модульные тесты
```

## Отчёт

`report/Отчёт_курсовая.docx` — титульный лист + теория, код, результаты проверок.
Пересборка (заново запускает все проверки): `pip install python-docx && python3 report/build_report.py`.
На титульном листе жёлтым подсвечены поля, которые нужно заполнить вручную.

## Файлы

| Файл | Назначение |
| --- | --- |
| `containers.h` | собственные `DynamicArray`, `Stack`, `Queue` (стандартные контейнеры не используются) |
| `graph.h`, `graph.cpp` | сортировка слиянием, матрица/список смежности, матрица инцидентности, BFS/DFS, union-find, Краскал |
| `main.cpp` | ввод/вывод, проверка данных, режим `--demo` |
| `tests/selftest.cpp` | модульные тесты |
| `examples/` | примеры входных данных |
| `report/` | генератор отчёта, сам отчёт, отчёт стресс-теста на 50 вершинах |
