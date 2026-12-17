// graph.cpp -- реализация объявлений из graph.h.
#include "graph.h"

#include <algorithm>
#include <queue>

namespace graph {

// ---------------------------------------------------------------------------
// Сортировка
// ---------------------------------------------------------------------------

bool edge_less(const Edge& a, const Edge& b) {
    if (a.w != b.w) return a.w < b.w;
    if (a.u != b.u) return a.u < b.u;
    return a.v < b.v;
}

namespace {
bool string_less(const std::string& a, const std::string& b) { return a < b; }
}  // namespace

void sort_edges(std::vector<Edge>& edges) { merge_sort(edges, edge_less); }

void sort_strings(std::vector<std::string>& items) { merge_sort(items, string_less); }

// ---------------------------------------------------------------------------
// Матрица смежности
// ---------------------------------------------------------------------------

AdjacencyMatrix::AdjacencyMatrix(int vertices)
    : n_(vertices), a_(vertices, std::vector<int>(vertices, 0)) {}

void AdjacencyMatrix::add_edge(int i, int j, int w) {
    a_[i][j] = w;
    a_[j][i] = w;
}

std::vector<Edge> AdjacencyMatrix::edges() const {
    std::vector<Edge> result;
    for (int i = 0; i < n_; ++i) {
        for (int j = i + 1; j < n_; ++j) {
            if (a_[i][j] > 0) {
                Edge e = {i, j, a_[i][j]};
                result.push_back(e);
            }
        }
    }
    return result;
}

AdjacencyList AdjacencyMatrix::to_list() const {
    AdjacencyList list(n_);
    std::vector<Edge> all = edges();
    for (std::size_t k = 0; k < all.size(); ++k) list.add_edge(all[k].u, all[k].v, all[k].w);
    return list;
}

IncidenceMatrix AdjacencyMatrix::to_incidence() const { return IncidenceMatrix(n_, edges()); }

// ---------------------------------------------------------------------------
// Список смежности
// ---------------------------------------------------------------------------

AdjacencyList::AdjacencyList(int vertices) : adj_(vertices) {}

void AdjacencyList::add_edge(int u, int v, int w) {
    adj_[u].push_back(std::make_pair(v, w));
    adj_[v].push_back(std::make_pair(u, w));
}

std::vector<Edge> AdjacencyList::edges() const {
    std::vector<Edge> result;
    for (int u = 0; u < size(); ++u) {
        for (std::size_t k = 0; k < adj_[u].size(); ++k) {
            int v = adj_[u][k].first;
            if (u < v) {  // каждое ребро хранится дважды -- берём одну копию
                Edge e = {u, v, adj_[u][k].second};
                result.push_back(e);
            }
        }
    }
    return result;
}

// ---------------------------------------------------------------------------
// Матрица инцидентности
// ---------------------------------------------------------------------------

IncidenceMatrix::IncidenceMatrix(int vertices, const std::vector<Edge>& edges)
    : n_(vertices),
      m_(static_cast<int>(edges.size())),
      b_(vertices, std::vector<int>(edges.size(), 0)) {
    for (int e = 0; e < m_; ++e) {
        b_[edges[e].u][e] = edges[e].w;
        b_[edges[e].v][e] = edges[e].w;
    }
}

std::vector<Edge> IncidenceMatrix::edges() const {
    std::vector<Edge> result;
    for (int e = 0; e < m_; ++e) {
        int ends[2] = {-1, -1};
        int count = 0;
        int w = 0;
        for (int v = 0; v < n_ && count < 2; ++v) {
            if (b_[v][e] > 0) {
                ends[count++] = v;
                w = b_[v][e];
            }
        }
        if (count == 2) {
            Edge edge = {ends[0], ends[1], w};
            result.push_back(edge);
        }
    }
    return result;
}

// ---------------------------------------------------------------------------
// Обходы
// ---------------------------------------------------------------------------

namespace {

void dfs_visit(const AdjacencyList& g, int v, std::vector<char>& seen, std::vector<int>& order) {
    seen[v] = 1;
    order.push_back(v);
    // Соседей нужно перебирать по возрастанию индекса, для этого копируем и
    // сортируем номера (список смежности хранит их в порядке добавления).
    std::vector<int> next;
    for (std::size_t k = 0; k < g.neighbors(v).size(); ++k) next.push_back(g.neighbors(v)[k].first);
    std::sort(next.begin(), next.end());
    for (std::size_t k = 0; k < next.size(); ++k) {
        if (!seen[next[k]]) dfs_visit(g, next[k], seen, order);
    }
}

void dfs_visit(const AdjacencyMatrix& g, int v, std::vector<char>& seen, std::vector<int>& order) {
    seen[v] = 1;
    order.push_back(v);
    for (int to = 0; to < g.size(); ++to) {
        if (g.weight(v, to) > 0 && !seen[to]) dfs_visit(g, to, seen, order);
    }
}

}  // namespace

std::vector<int> bfs(const AdjacencyList& g, int start) {
    std::vector<int> order;
    std::vector<char> seen(g.size(), 0);
    std::queue<int> queue;
    seen[start] = 1;
    queue.push(start);
    while (!queue.empty()) {
        int v = queue.front();
        queue.pop();
        order.push_back(v);
        std::vector<int> next;
        for (std::size_t k = 0; k < g.neighbors(v).size(); ++k) next.push_back(g.neighbors(v)[k].first);
        std::sort(next.begin(), next.end());
        for (std::size_t k = 0; k < next.size(); ++k) {
            if (!seen[next[k]]) {
                seen[next[k]] = 1;
                queue.push(next[k]);
            }
        }
    }
    return order;
}

std::vector<int> dfs(const AdjacencyList& g, int start) {
    std::vector<int> order;
    std::vector<char> seen(g.size(), 0);
    dfs_visit(g, start, seen, order);
    return order;
}

std::vector<int> bfs(const AdjacencyMatrix& g, int start) {
    std::vector<int> order;
    std::vector<char> seen(g.size(), 0);
    std::queue<int> queue;
    seen[start] = 1;
    queue.push(start);
    while (!queue.empty()) {
        int v = queue.front();
        queue.pop();
        order.push_back(v);
        for (int to = 0; to < g.size(); ++to) {
            if (g.weight(v, to) > 0 && !seen[to]) {
                seen[to] = 1;
                queue.push(to);
            }
        }
    }
    return order;
}

std::vector<int> dfs(const AdjacencyMatrix& g, int start) {
    std::vector<int> order;
    std::vector<char> seen(g.size(), 0);
    dfs_visit(g, start, seen, order);
    return order;
}

bool is_connected(const AdjacencyList& g) {
    if (g.size() == 0) return true;
    return static_cast<int>(bfs(g, 0).size()) == g.size();
}

// ---------------------------------------------------------------------------
// Система непересекающихся множеств
// ---------------------------------------------------------------------------

DisjointSet::DisjointSet(int n) : parent_(n), rank_(n, 0), components_(n) {
    for (int i = 0; i < n; ++i) parent_[i] = i;
}

int DisjointSet::find(int x) {
    int root = x;
    while (parent_[root] != root) root = parent_[root];
    // Сжатие путей: все вершины пути напрямую подвешиваем к корню.
    while (parent_[x] != root) {
        int next = parent_[x];
        parent_[x] = root;
        x = next;
    }
    return root;
}

bool DisjointSet::unite(int a, int b) {
    a = find(a);
    b = find(b);
    if (a == b) return false;
    // Объединение по рангу: меньшее дерево подвешиваем к большему.
    if (rank_[a] < rank_[b]) std::swap(a, b);
    parent_[b] = a;
    if (rank_[a] == rank_[b]) ++rank_[a];
    --components_;
    return true;
}

// ---------------------------------------------------------------------------
// Алгоритм Краскала
// ---------------------------------------------------------------------------

SpanningTree kruskal(int vertices, std::vector<Edge> edges, std::vector<KruskalStep>* steps) {
    sort_edges(edges);

    DisjointSet sets(vertices);
    SpanningTree tree;
    tree.total_weight = 0;
    for (std::size_t k = 0; k < edges.size(); ++k) {
        bool taken = sets.unite(edges[k].u, edges[k].v);
        if (taken) {
            tree.edges.push_back(edges[k]);
            tree.total_weight += edges[k].w;
        }
        if (steps) {
            KruskalStep step = {edges[k], taken};
            steps->push_back(step);
        }
    }
    tree.spanning = (sets.components() <= 1);
    return tree;
}

}  // namespace graph
