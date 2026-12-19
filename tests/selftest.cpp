#include <cstdio>
#include <cstdlib>
#include <string>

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

static bool int_less(int a, int b) { return a < b; }

struct PairByFirst {
    bool operator()(const Neighbor& a, const Neighbor& b) const { return a.to < b.to; }
};

static bool same_edges(DynamicArray<Edge> a, DynamicArray<Edge> b) {
    sort_edges(a);
    sort_edges(b);
    if (a.size() != b.size()) return false;
    for (std::size_t i = 0; i < a.size(); ++i)
        if (a[i].u != b[i].u || a[i].v != b[i].v || a[i].w != b[i].w) return false;
    return true;
}

static bool equals(const DynamicArray<int>& a, const int* expected, std::size_t n) {
    if (a.size() != n) return false;
    for (std::size_t i = 0; i < n; ++i)
        if (a[i] != expected[i]) return false;
    return true;
}

static AdjacencyMatrix sample() {
    AdjacencyMatrix m(7);
    m.add_edge(0, 1, 7); m.add_edge(0, 3, 5); m.add_edge(1, 2, 8); m.add_edge(1, 3, 9);
    m.add_edge(1, 4, 7); m.add_edge(2, 4, 5); m.add_edge(3, 4, 15); m.add_edge(3, 5, 6);
    m.add_edge(4, 5, 8); m.add_edge(4, 6, 9); m.add_edge(5, 6, 11);
    return m;
}

int main() {
    std::srand(1);
    for (int round = 0; round < 200; ++round) {
        DynamicArray<int> v;
        int len = std::rand() % 60;
        int counts[20] = {0};
        for (int i = 0; i < len; ++i) {
            int x = std::rand() % 20;
            v.push_back(x);
            ++counts[x];
        }
        merge_sort(v, int_less);
        bool ok = (static_cast<int>(v.size()) == len);
        for (std::size_t i = 1; i < v.size(); ++i)
            if (v[i - 1] > v[i]) ok = false;
        for (std::size_t i = 0; i < v.size(); ++i) --counts[v[i]];
        for (int c = 0; c < 20; ++c)
            if (counts[c] != 0) ok = false;
        CHECK(ok);
    }
    {
        DynamicArray<Neighbor> p;
        for (int i = 0; i < 30; ++i) {
            Neighbor n = {i % 3, i};
            p.push_back(n);
        }
        merge_sort(p, PairByFirst());
        bool stable = true;
        for (std::size_t i = 1; i < p.size(); ++i)
            if (p[i - 1].to == p[i].to && p[i - 1].w > p[i].w) stable = false;
        CHECK(stable);
    }
    {
        DynamicArray<std::string> s;
        s.push_back("b"); s.push_back("a c"); s.push_back("a b"); s.push_back("ab");
        sort_strings(s);
        CHECK(s[0] == "a b" && s[1] == "a c" && s[2] == "ab" && s[3] == "b");
    }

    {
        DynamicArray<int> a;
        CHECK(a.empty());
        for (int i = 0; i < 100; ++i) a.push_back(i);
        CHECK(a.size() == 100 && a[0] == 0 && a[99] == 99 && a.back() == 99);
        DynamicArray<int> copy = a;
        a[0] = 42;
        CHECK(copy[0] == 0);
        CHECK(a.pop_back() == 99 && a.size() == 99);
        a.push_back(a[0]);
        CHECK(a.back() == 42);
        bool thrown = false;
        try { a[1000]; } catch (const std::out_of_range&) { thrown = true; }
        CHECK(thrown);
        Stack<int> st;
        CHECK(st.empty());
        st.push(1); st.push(2); st.push(3);
        CHECK(st.top() == 3 && st.pop() == 3 && st.pop() == 2 && st.pop() == 1 && st.empty());
        Queue<int> q;
        CHECK(q.empty());
        q.push(1); q.push(2); q.push(3);
        CHECK(q.front() == 1 && q.pop() == 1 && q.pop() == 2);
        q.push(4);
        CHECK(q.pop() == 3 && q.pop() == 4 && q.empty() && q.size() == 0);
    }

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
        CHECK(ends == 2);
    }
    CHECK(m.weight(0, 1) == 7 && m.weight(1, 0) == 7 && m.weight(0, 2) == 0);

    {
        const int bfs_expected[] = {0, 1, 3, 2, 4, 5, 6};
        const int dfs_expected[] = {0, 1, 2, 4, 3, 5, 6};
        CHECK(equals(bfs(l, 0), bfs_expected, 7));
        CHECK(equals(bfs(m, 0), bfs_expected, 7));
        CHECK(equals(dfs(l, 0), dfs_expected, 7));
        CHECK(equals(dfs(m, 0), dfs_expected, 7));
        CHECK(is_connected(l));
        AdjacencyList two(4);
        two.add_edge(0, 1, 1);
        two.add_edge(2, 3, 1);
        CHECK(!is_connected(two));
        CHECK(bfs(two, 0).size() == 2 && dfs(two, 2).size() == 2);
    }

    {
        DisjointSet s(6);
        CHECK(s.components() == 6);
        CHECK(s.unite(0, 1) && s.unite(2, 3) && s.unite(1, 3));
        CHECK(!s.unite(0, 2));
        CHECK(s.find(0) == s.find(3) && s.find(0) != s.find(4));
        CHECK(s.components() == 3);
    }

    {
        DynamicArray<KruskalStep> steps;
        SpanningTree t = kruskal(7, m.edges(), &steps);
        CHECK(t.spanning && t.total_weight == 39 && t.edges.size() == 6);
        CHECK(steps.size() == 11);
        SpanningTree t2 = kruskal(4, AdjacencyMatrix(4).edges());
        CHECK(!t2.spanning && t2.edges.empty());
        SpanningTree t3 = kruskal(1, DynamicArray<Edge>());
        CHECK(t3.spanning && t3.total_weight == 0);
    }

    std::printf("checks: %d, failed: %d\n", checks, failed);
    return failed == 0 ? 0 : 1;
}
