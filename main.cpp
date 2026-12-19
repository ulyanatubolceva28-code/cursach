#include <iostream>
#include <string>

#include "graph.h"

namespace {

typedef DynamicArray<std::string> Strings;

struct InputError {
    std::string message;
    explicit InputError(const std::string& m) : message(m) {}
};

bool is_space(char c) {
    return c == ' ' || c == '\t' || c == '\r' || c == '\n' || c == '\v' || c == '\f';
}

Strings split_lines(const std::string& text) {
    Strings lines;
    std::string current;
    for (std::size_t i = 0; i < text.size(); ++i) {
        if (text[i] == '\n') {
            lines.push_back(current);
            current.clear();
        } else {
            current += text[i];
        }
    }
    lines.push_back(current);
    for (std::size_t i = 0; i < lines.size(); ++i) {
        if (!lines[i].empty() && lines[i][lines[i].size() - 1] == '\r') {
            lines[i].erase(lines[i].size() - 1);
        }
    }
    return lines;
}

Strings split_words(const std::string& line) {
    Strings words;
    std::string current;
    for (std::size_t i = 0; i < line.size(); ++i) {
        if (is_space(line[i])) {
            if (!current.empty()) {
                words.push_back(current);
                current.clear();
            }
        } else {
            current += line[i];
        }
    }
    if (!current.empty()) words.push_back(current);
    return words;
}

int parse_weight(const std::string& token) {
    if (token.empty()) throw InputError("invalid weight: " + token);
    int value = 0;
    for (std::size_t i = 0; i < token.size(); ++i) {
        if (token[i] < '0' || token[i] > '9') throw InputError("invalid weight: " + token);
        value = value * 10 + (token[i] - '0');
        if (value > graph::MAX_WEIGHT) throw InputError("invalid weight: " + token);
    }
    return value;
}

struct Input {
    Strings names;
    graph::AdjacencyMatrix matrix;
    Strings echo;
};

Input parse_input(const std::string& text) {
    Strings lines = split_lines(text);
    Input in;
    in.names = split_words(lines[0]);
    const std::size_t n = in.names.size();
    if (n == 0) throw InputError("empty input");

    for (std::size_t i = 0; i < n; ++i) {
        for (std::size_t j = i + 1; j < n; ++j) {
            if (in.names[i] == in.names[j]) throw InputError("duplicate vertex: " + in.names[i]);
        }
    }
    if (lines.size() < n + 1) throw InputError("invalid matrix");

    in.matrix = graph::AdjacencyMatrix(static_cast<int>(n));
    for (std::size_t i = 0; i < n; ++i) {
        Strings row = split_words(lines[i + 1]);
        if (row.size() != n) throw InputError("invalid matrix");
        for (std::size_t j = 0; j < n; ++j) {
            int w = parse_weight(row[j]);
            if (j > i && w > 0) in.matrix.add_edge(static_cast<int>(i), static_cast<int>(j), w);
        }
    }
    for (std::size_t i = 0; i <= n; ++i) in.echo.push_back(lines[i]);
    return in;
}

std::string join(const Strings& parts, const std::string& sep) {
    std::string result;
    for (std::size_t i = 0; i < parts.size(); ++i) {
        if (i) result += sep;
        result += parts[i];
    }
    return result;
}

Strings edge_lines(const Strings& names, const DynamicArray<graph::Edge>& edges) {
    Strings lines;
    for (std::size_t k = 0; k < edges.size(); ++k) {
        std::string a = names[edges[k].u];
        std::string b = names[edges[k].v];
        if (b < a) a.swap(b);
        lines.push_back(a + " " + b);
    }
    graph::sort_strings(lines);
    return lines;
}

std::string order_text(const Strings& names, const DynamicArray<int>& order) {
    Strings parts;
    for (std::size_t i = 0; i < order.size(); ++i) parts.push_back(names[order[i]]);
    return join(parts, " -> ");
}

void print_demo(const Input& in, const graph::AdjacencyList& list,
                const graph::IncidenceMatrix& inc, const DynamicArray<graph::Edge>& edges) {
    const Strings& names = in.names;
    const int n = static_cast<int>(names.size());

    std::cout << "== Матрица смежности ==\n";
    for (int i = 0; i < n; ++i) {
        std::cout << "  " << names[i] << ":";
        for (int j = 0; j < n; ++j) std::cout << ' ' << in.matrix.weight(i, j);
        std::cout << '\n';
    }

    std::cout << "\n== Список смежности (сосед:вес) ==\n";
    for (int v = 0; v < n; ++v) {
        std::cout << "  " << names[v] << " ->";
        for (std::size_t k = 0; k < list.neighbors(v).size(); ++k) {
            std::cout << ' ' << names[list.neighbors(v)[k].to] << ':' << list.neighbors(v)[k].w;
        }
        std::cout << '\n';
    }

    std::cout << "\n== Матрица инцидентности (строки -- вершины, столбцы -- рёбра) ==\n  ребра:";
    for (int e = 0; e < inc.edge_count(); ++e) {
        std::cout << ' ' << names[edges[e].u] << '-' << names[edges[e].v];
    }
    std::cout << '\n';
    for (int v = 0; v < n; ++v) {
        std::cout << "  " << names[v] << ":";
        for (int e = 0; e < inc.edge_count(); ++e) std::cout << ' ' << inc.at(v, e);
        std::cout << '\n';
    }

    std::cout << "\n== Обходы графа из вершины " << names[0] << " ==\n";
    std::cout << "  BFS (список смежности):   " << order_text(names, graph::bfs(list, 0)) << '\n';
    std::cout << "  DFS (список смежности):   " << order_text(names, graph::dfs(list, 0)) << '\n';
    std::cout << "  BFS (матрица смежности):  " << order_text(names, graph::bfs(in.matrix, 0)) << '\n';
    std::cout << "  DFS (матрица смежности):  " << order_text(names, graph::dfs(in.matrix, 0)) << '\n';

    DynamicArray<graph::KruskalStep> steps;
    graph::SpanningTree tree = graph::kruskal(n, edges, &steps);
    std::cout << "\n== Алгоритм Краскала: рёбра по возрастанию веса ==\n";
    for (std::size_t k = 0; k < steps.size(); ++k) {
        const graph::KruskalStep& s = steps[k];
        std::cout << "  " << names[s.edge.u] << " " << names[s.edge.v] << " (вес " << s.edge.w << "): "
                  << (s.taken ? "берём" : "пропускаем (цикл)") << '\n';
    }
    std::cout << "  Вес остова: " << tree.total_weight << '\n';
}

}

int main(int argc, char** argv) {
    bool demo = false;
    for (int i = 1; i < argc; ++i) {
        if (std::string(argv[i]) == "--demo") demo = true;
    }

    std::string text;
    char ch;
    while (std::cin.get(ch)) text += ch;

    try {
        Input in = parse_input(text);
        const int n = static_cast<int>(in.names.size());
        graph::AdjacencyList list = in.matrix.to_list();
        graph::IncidenceMatrix incidence = in.matrix.to_incidence();
        if (!graph::is_connected(list)) throw InputError("graph is disconnected");
        DynamicArray<graph::Edge> edges = incidence.edges();

        if (demo) {
            print_demo(in, list, incidence, edges);
            return 0;
        }

        graph::SpanningTree tree = graph::kruskal(n, edges);
        graph::AdjacencyList tree_list(n);
        for (std::size_t k = 0; k < tree.edges.size(); ++k) {
            tree_list.add_edge(tree.edges[k].u, tree.edges[k].v, tree.edges[k].w);
        }
        if (!tree.spanning || static_cast<int>(tree.edges.size()) != n - 1 ||
            static_cast<int>(graph::dfs(tree_list, 0).size()) != n) {
            throw InputError("graph is disconnected");
        }

        for (std::size_t i = 0; i < in.echo.size(); ++i) std::cout << in.echo[i] << '\n';
        std::cout << '\n';
        Strings result = edge_lines(in.names, tree.edges);
        for (std::size_t i = 0; i < result.size(); ++i) std::cout << result[i] << '\n';
        std::cout << tree.total_weight << '\n';
    } catch (const InputError& e) {
        std::cerr << "Error: " << e.message << '\n';
        return 1;
    }
    return 0;
}
