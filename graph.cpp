#include "graph.h"

namespace graph {

bool edge_less(const Edge& a, const Edge& b) {
    if (a.w != b.w) return a.w < b.w;
    if (a.u != b.u) return a.u < b.u;
    return a.v < b.v;
}

namespace {

bool string_less(const std::string& a, const std::string& b) { return a < b; }

bool int_less(int a, int b) { return a < b; }

DynamicArray<int> sorted_neighbors(const AdjacencyList& g, int v) {
    DynamicArray<int> result;
    const DynamicArray<Neighbor>& list = g.neighbors(v);
    for (std::size_t k = 0; k < list.size(); ++k) result.push_back(list[k].to);
    merge_sort(result, int_less);
    return result;
}

}

void sort_edges(DynamicArray<Edge>& edges) { merge_sort(edges, edge_less); }

void sort_strings(DynamicArray<std::string>& items) { merge_sort(items, string_less); }

AdjacencyMatrix::AdjacencyMatrix(int vertices)
    : n_(vertices), a_(vertices, DynamicArray<int>(vertices, 0)) {}

void AdjacencyMatrix::add_edge(int i, int j, int w) {
    a_[i][j] = w;
    a_[j][i] = w;
}

DynamicArray<Edge> AdjacencyMatrix::edges() const {
    DynamicArray<Edge> result;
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
    DynamicArray<Edge> all = edges();
    for (std::size_t k = 0; k < all.size(); ++k) list.add_edge(all[k].u, all[k].v, all[k].w);
    return list;
}

IncidenceMatrix AdjacencyMatrix::to_incidence() const { return IncidenceMatrix(n_, edges()); }

AdjacencyList::AdjacencyList(int vertices) : adj_(vertices) {}

void AdjacencyList::add_edge(int u, int v, int w) {
    Neighbor to_v = {v, w};
    Neighbor to_u = {u, w};
    adj_[u].push_back(to_v);
    adj_[v].push_back(to_u);
}

DynamicArray<Edge> AdjacencyList::edges() const {
    DynamicArray<Edge> result;
    for (int u = 0; u < size(); ++u) {
        for (std::size_t k = 0; k < adj_[u].size(); ++k) {
            int v = adj_[u][k].to;
            if (u < v) {
                Edge e = {u, v, adj_[u][k].w};
                result.push_back(e);
            }
        }
    }
    return result;
}

IncidenceMatrix::IncidenceMatrix(int vertices, const DynamicArray<Edge>& edges)
    : n_(vertices),
      m_(static_cast<int>(edges.size())),
      b_(vertices, DynamicArray<int>(edges.size(), 0)) {
    for (int e = 0; e < m_; ++e) {
        b_[edges[e].u][e] = edges[e].w;
        b_[edges[e].v][e] = edges[e].w;
    }
}

DynamicArray<Edge> IncidenceMatrix::edges() const {
    DynamicArray<Edge> result;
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

DynamicArray<int> bfs(const AdjacencyList& g, int start) {
    DynamicArray<int> order;
    DynamicArray<char> seen(g.size(), 0);
    Queue<int> queue;
    seen[start] = 1;
    queue.push(start);
    while (!queue.empty()) {
        int v = queue.pop();
        order.push_back(v);
        DynamicArray<int> next = sorted_neighbors(g, v);
        for (std::size_t k = 0; k < next.size(); ++k) {
            if (!seen[next[k]]) {
                seen[next[k]] = 1;
                queue.push(next[k]);
            }
        }
    }
    return order;
}

DynamicArray<int> dfs(const AdjacencyList& g, int start) {
    DynamicArray<int> order;
    DynamicArray<char> seen(g.size(), 0);
    Stack<int> stack;
    stack.push(start);
    while (!stack.empty()) {
        int v = stack.pop();
        if (seen[v]) continue;
        seen[v] = 1;
        order.push_back(v);
        DynamicArray<int> next = sorted_neighbors(g, v);
        for (std::size_t k = next.size(); k > 0; --k) {
            if (!seen[next[k - 1]]) stack.push(next[k - 1]);
        }
    }
    return order;
}

DynamicArray<int> bfs(const AdjacencyMatrix& g, int start) {
    DynamicArray<int> order;
    DynamicArray<char> seen(g.size(), 0);
    Queue<int> queue;
    seen[start] = 1;
    queue.push(start);
    while (!queue.empty()) {
        int v = queue.pop();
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

DynamicArray<int> dfs(const AdjacencyMatrix& g, int start) {
    DynamicArray<int> order;
    DynamicArray<char> seen(g.size(), 0);
    Stack<int> stack;
    stack.push(start);
    while (!stack.empty()) {
        int v = stack.pop();
        if (seen[v]) continue;
        seen[v] = 1;
        order.push_back(v);
        for (int to = g.size() - 1; to >= 0; --to) {
            if (g.weight(v, to) > 0 && !seen[to]) stack.push(to);
        }
    }
    return order;
}

bool is_connected(const AdjacencyList& g) {
    if (g.size() == 0) return true;
    return static_cast<int>(bfs(g, 0).size()) == g.size();
}

DisjointSet::DisjointSet(int n) : parent_(n), rank_(n, 0), components_(n) {
    for (int i = 0; i < n; ++i) parent_[i] = i;
}

int DisjointSet::find(int x) {
    int root = x;
    while (parent_[root] != root) root = parent_[root];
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
    if (rank_[a] < rank_[b]) {
        int t = a;
        a = b;
        b = t;
    }
    parent_[b] = a;
    if (rank_[a] == rank_[b]) ++rank_[a];
    --components_;
    return true;
}

SpanningTree kruskal(int vertices, DynamicArray<Edge> edges, DynamicArray<KruskalStep>* steps) {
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

}
