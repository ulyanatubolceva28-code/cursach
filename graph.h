#ifndef GRAPH_H
#define GRAPH_H

#include <cstddef>
#include <string>

#include "containers.h"

namespace graph {

struct Edge {
    int u;
    int v;
    int w;
};

struct Neighbor {
    int to;
    int w;
};

const int MAX_WEIGHT = 1023;

template <class T, class Less>
void merge_sort(DynamicArray<T>& items, Less less) {
    const std::size_t n = items.size();
    if (n < 2) return;
    DynamicArray<T> buffer(n);
    for (std::size_t width = 1; width < n; width *= 2) {
        for (std::size_t left = 0; left < n; left += 2 * width) {
            std::size_t mid = left + width < n ? left + width : n;
            std::size_t right = left + 2 * width < n ? left + 2 * width : n;
            std::size_t i = left, j = mid, k = left;
            while (i < mid && j < right) {
                if (less(items[j], items[i])) buffer[k++] = items[j++];
                else buffer[k++] = items[i++];
            }
            while (i < mid) buffer[k++] = items[i++];
            while (j < right) buffer[k++] = items[j++];
        }
        items.swap(buffer);
    }
}

bool edge_less(const Edge& a, const Edge& b);
void sort_edges(DynamicArray<Edge>& edges);
void sort_strings(DynamicArray<std::string>& items);

class AdjacencyList;
class IncidenceMatrix;

class AdjacencyMatrix {
public:
    explicit AdjacencyMatrix(int vertices = 0);

    int size() const { return n_; }
    int weight(int i, int j) const { return a_[i][j]; }
    void add_edge(int i, int j, int w);
    DynamicArray<Edge> edges() const;

    AdjacencyList to_list() const;
    IncidenceMatrix to_incidence() const;

private:
    int n_;
    DynamicArray<DynamicArray<int> > a_;
};

class AdjacencyList {
public:
    explicit AdjacencyList(int vertices = 0);

    int size() const { return static_cast<int>(adj_.size()); }
    void add_edge(int u, int v, int w);
    const DynamicArray<Neighbor>& neighbors(int v) const { return adj_[v]; }
    DynamicArray<Edge> edges() const;

private:
    DynamicArray<DynamicArray<Neighbor> > adj_;
};

class IncidenceMatrix {
public:
    IncidenceMatrix(int vertices, const DynamicArray<Edge>& edges);

    int vertices() const { return n_; }
    int edge_count() const { return m_; }
    int at(int v, int e) const { return b_[v][e]; }
    DynamicArray<Edge> edges() const;

private:
    int n_;
    int m_;
    DynamicArray<DynamicArray<int> > b_;
};

DynamicArray<int> bfs(const AdjacencyList& g, int start);
DynamicArray<int> dfs(const AdjacencyList& g, int start);
DynamicArray<int> bfs(const AdjacencyMatrix& g, int start);
DynamicArray<int> dfs(const AdjacencyMatrix& g, int start);

bool is_connected(const AdjacencyList& g);

class DisjointSet {
public:
    explicit DisjointSet(int n);

    int find(int x);
    bool unite(int a, int b);
    int components() const { return components_; }

private:
    DynamicArray<int> parent_;
    DynamicArray<int> rank_;
    int components_;
};

struct KruskalStep {
    Edge edge;
    bool taken;
};

struct SpanningTree {
    DynamicArray<Edge> edges;
    long long total_weight;
    bool spanning;
};

SpanningTree kruskal(int vertices, DynamicArray<Edge> edges,
                     DynamicArray<KruskalStep>* steps = 0);

}

#endif
