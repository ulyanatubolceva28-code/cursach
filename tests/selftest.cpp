// Модульные проверки структур данных и алгоритмов из graph.h.
// Сборка и запуск из корня проекта:
//   g++ -std=c++11 -Wall -Wextra -I. tests/selftest.cpp graph.cpp -o selftest && ./selftest
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

#include "graph.h"

using namespace graph;

static int checks = 0, failed = 0;

#define CHECK(cond)                                                      \
    do {                                                                 \
        ++checks;                                                        \
        if (!(cond)) {                                                   \
            ++failed;                                                    \
            std::printf("FAIL  %s:%d  %s\n", __FILE__, __LINE__, #cond); \
        }                                                                \
    } while (0)

static bool same_edges(std::vector<Edge> a, std::vector<Edge> b) {
    sort_edges(a);
    sort_edges(b);
    if (a.size() != b.size()) return false;
    for (std::size_t i = 0; i < a.size(); ++i)
        if (a[i].u != b[i].u || a[i].v != b[i].v || a[i].w != b[i].w) return false;
    return true;
}

static AdjacencyMatrix sample() {
    // 0-1(7) 0-3(5) 1-2(8) 1-3(9) 1-4(7) 2-4(5) 3-4(15) 3-5(6) 4-5(8) 4-6(9) 5-6(11)
    AdjacencyMatrix m(7);
    m.add_edge(0, 1, 7); m.add_edge(0, 3, 5); m.add_edge(1, 2, 8); m.add_edge(1, 3, 9);
    m.add_edge(1, 4, 7); m.add_edge(2, 4, 5); m.add_edge(3, 4, 15); m.add_edge(3, 5, 6);
    m.add_edge(4, 5, 8); m.add_edge(4, 6, 9); m.add_edge(5, 6, 11);
    return m;
}

int main() {
    // --- сортировка ---
    std::srand(1);
    for (int round = 0; round < 200; ++round) {
        std::vector<int> v(std::rand() % 60), expected;
        for (std::size_t i = 0; i < v.size(); ++i) v[i] = std::rand() % 20;
        expected = v;
        std::sort(expected.begin(), expected.end());
        merge_sort(v, std::less<int>());
        CHECK(v == expected);
    }
    {   // устойчивость: равные по первому полю сохраняют исходный порядок
        std::vector<std::pair<int, int> > p;
        for (int i = 0; i < 30; ++i) p.push_back(std::make_pair(i % 3, i));
        struct ByFirst { bool operator()(const std::pair<int, int>& a, const std::pair<int, int>& b) const { return a.first < b.first; } };
        merge_sort(p, ByFirst());
        bool stable = true;
        for (std::size_t i = 1; i < p.size(); ++i)
            if (p[i - 1].first == p[i].first && p[i - 1].second > p[i].second) stable = false;
        CHECK(stable);
    }
    {
        std::vector<std::string> s;
        s.push_back("b"); s.push_back("a c"); s.push_back("a b"); s.push_back("ab");
        sort_strings(s);
        CHECK(s[0] == "a b" && s[1] == "a c" && s[2] == "ab" && s[3] == "b");
    }

    // --- три представления описывают один и тот же граф ---
    AdjacencyMatrix m = sample();
    AdjacencyList l = m.to_list();
    IncidenceMatrix inc = m.to_incidence();
    CHECK(m.edges().size() == 11);
    CHECK(inc.edge_count() == 11 && inc.vertices() == 7);
    CHECK(same_edges(m.edges(), l.edges()));
    CHECK(same_edges(m.edges(), inc.edges()));
    for (int e = 0; e < inc.edge_count(); ++e) {
        int ends = 0;
        for (int v = 0; v < inc.vertices(); ++v) if (inc.at(v, e) > 0) ++ends;
        CHECK(ends == 2);  // в каждом столбце ровно два конца ребра
    }
    CHECK(m.weight(0, 1) == 7 && m.weight(1, 0) == 7 && m.weight(0, 2) == 0);

    // --- обходы ---
    {
        const int bfs_expected[] = {0, 1, 3, 2, 4, 5, 6};
        const int dfs_expected[] = {0, 1, 2, 4, 3, 5, 6};
        std::vector<int> be(bfs_expected, bfs_expected + 7), de(dfs_expected, dfs_expected + 7);
        CHECK(bfs(l, 0) == be);
        CHECK(bfs(m, 0) == be);
        CHECK(dfs(l, 0) == de);
        CHECK(dfs(m, 0) == de);
        CHECK(is_connected(l));
        AdjacencyList two(4);
        two.add_edge(0, 1, 1);
        two.add_edge(2, 3, 1);
        CHECK(!is_connected(two));
        CHECK(bfs(two, 0).size() == 2 && dfs(two, 2).size() == 2);
    }

    // --- система непересекающихся множеств ---
    {
        DisjointSet s(6);
        CHECK(s.components() == 6);
        CHECK(s.unite(0, 1) && s.unite(2, 3) && s.unite(1, 3));
        CHECK(!s.unite(0, 2));
        CHECK(s.find(0) == s.find(3) && s.find(0) != s.find(4));
        CHECK(s.components() == 3);
    }

    // --- Краскал ---
    {
        std::vector<KruskalStep> steps;
        SpanningTree t = kruskal(7, m.edges(), &steps);
        CHECK(t.spanning && t.total_weight == 39 && t.edges.size() == 6);
        CHECK(steps.size() == 11);
        SpanningTree t2 = kruskal(4, AdjacencyMatrix(4).edges());
        CHECK(!t2.spanning && t2.edges.empty());
        SpanningTree t3 = kruskal(1, std::vector<Edge>());
        CHECK(t3.spanning && t3.total_weight == 0);
    }

    std::printf("checks: %d, failed: %d\n", checks, failed);
    return failed == 0 ? 0 : 1;
}
