// graph.h -- хранение графов, обходы, сортировка, система непересекающихся
// множеств и алгоритм Краскала (поиск минимального остова).
//
// Стандарт: C++11.
#ifndef GRAPH_H
#define GRAPH_H

#include <string>
#include <utility>
#include <vector>

namespace graph {

// ---------------------------------------------------------------------------
// Ребро неориентированного взвешенного графа. Вершины задаются индексами,
// при этом всегда u < v (так ребро однозначно определено и сортируется
// одинаково на всех запусках).
// ---------------------------------------------------------------------------
struct Edge {
    int u;
    int v;
    int w;
};

// Ограничения из задания.
const int MAX_WEIGHT = 1023;  // вес ребра: 1..1023, 0 в матрице = «ребра нет»

// ---------------------------------------------------------------------------
// 1. Сортировка
// ---------------------------------------------------------------------------

// Сортировка слиянием (устойчивая, O(n log n)). Написана вручную, чтобы
// продемонстрировать сортировку; используется и для рёбер, и для строк.
template <class T, class Less>
void merge_sort(std::vector<T>& items, Less less) {
    const std::size_t n = items.size();
    if (n < 2) return;
    std::vector<T> buffer(n);
    // Снизу вверх: сливаем блоки длины 1, 2, 4, ...
    for (std::size_t width = 1; width < n; width *= 2) {
        for (std::size_t left = 0; left < n; left += 2 * width) {
            std::size_t mid = left + width < n ? left + width : n;
            std::size_t right = left + 2 * width < n ? left + 2 * width : n;
            std::size_t i = left, j = mid, k = left;
            while (i < mid && j < right) {
                // Берём правый элемент, только если он строго меньше левого
                // -- это и даёт устойчивость.
                if (less(items[j], items[i])) buffer[k++] = items[j++];
                else buffer[k++] = items[i++];
            }
            while (i < mid) buffer[k++] = items[i++];
            while (j < right) buffer[k++] = items[j++];
        }
        items.swap(buffer);
    }
}

// Порядок рёбер для Краскала: по весу, при равенстве -- по индексам вершин.
bool edge_less(const Edge& a, const Edge& b);

// Сортировка рёбер (вес, u, v).
void sort_edges(std::vector<Edge>& edges);

// Сортировка строк в лексикографическом порядке.
void sort_strings(std::vector<std::string>& items);

// ---------------------------------------------------------------------------
// 2. Хранение графов
// ---------------------------------------------------------------------------

class AdjacencyList;
class IncidenceMatrix;

// Матрица смежности: a[i][j] = вес ребра i--j, 0 -- ребра нет.
class AdjacencyMatrix {
public:
    explicit AdjacencyMatrix(int vertices = 0);

    int size() const { return n_; }
    int weight(int i, int j) const { return a_[i][j]; }
    // Добавляет (или заменяет) неориентированное ребро i--j.
    void add_edge(int i, int j, int w);
    // Все рёбра (по верхнему треугольнику), u < v.
    std::vector<Edge> edges() const;

    AdjacencyList to_list() const;
    IncidenceMatrix to_incidence() const;

private:
    int n_;
    std::vector<std::vector<int> > a_;
};

// Список смежности: для каждой вершины -- список пар (сосед, вес).
class AdjacencyList {
public:
    explicit AdjacencyList(int vertices = 0);

    int size() const { return static_cast<int>(adj_.size()); }
    void add_edge(int u, int v, int w);
    const std::vector<std::pair<int, int> >& neighbors(int v) const { return adj_[v]; }
    std::vector<Edge> edges() const;

private:
    std::vector<std::vector<std::pair<int, int> > > adj_;
};

// Матрица инцидентности: строки -- вершины, столбцы -- рёбра.
// b[v][e] = вес ребра e, если вершина v является его концом, иначе 0.
// (В невзвешенном графе здесь стояли бы просто единицы.)
class IncidenceMatrix {
public:
    IncidenceMatrix(int vertices, const std::vector<Edge>& edges);

    int vertices() const { return n_; }
    int edge_count() const { return m_; }
    int at(int v, int e) const { return b_[v][e]; }
    // Восстанавливает список рёбер: в каждом столбце ровно два ненулевых
    // значения -- концы ребра.
    std::vector<Edge> edges() const;

private:
    int n_;
    int m_;
    std::vector<std::vector<int> > b_;
};

// ---------------------------------------------------------------------------
// 3. Обходы графа. Возвращают вершины в порядке посещения (только компонента
// связности, содержащая start). Соседи просматриваются по возрастанию индекса.
// ---------------------------------------------------------------------------
std::vector<int> bfs(const AdjacencyList& g, int start);  // в ширину
std::vector<int> dfs(const AdjacencyList& g, int start);  // в глубину
std::vector<int> bfs(const AdjacencyMatrix& g, int start);
std::vector<int> dfs(const AdjacencyMatrix& g, int start);

// Связен ли граф (обход в ширину из вершины 0 достигает всех вершин).
bool is_connected(const AdjacencyList& g);

// ---------------------------------------------------------------------------
// 4. Система непересекающихся множеств (union-find)
// ---------------------------------------------------------------------------
class DisjointSet {
public:
    explicit DisjointSet(int n);

    int find(int x);              // представитель множества (со сжатием путей)
    bool unite(int a, int b);     // объединение по рангу; false, если уже вместе
    int components() const { return components_; }

private:
    std::vector<int> parent_;
    std::vector<int> rank_;
    int components_;
};

// ---------------------------------------------------------------------------
// 5. Алгоритм Краскала
// ---------------------------------------------------------------------------

// Один шаг алгоритма (для демонстрации).
struct KruskalStep {
    Edge edge;
    bool taken;  // true -- ребро вошло в остов, false -- замкнуло бы цикл
};

struct SpanningTree {
    std::vector<Edge> edges;  // рёбра остова в порядке добавления
    long long total_weight;
    bool spanning;            // true, если остов охватывает все вершины
};

// vertices -- число вершин; edges -- любые рёбра графа (будут отсортированы).
// Если steps != 0, в него записывается протокол работы алгоритма.
SpanningTree kruskal(int vertices, std::vector<Edge> edges,
                     std::vector<KruskalStep>* steps = 0);

}  // namespace graph

#endif  // GRAPH_H
