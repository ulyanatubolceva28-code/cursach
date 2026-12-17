#!/usr/bin/env python3
"""
Hash, compile and fuzz the Kruskal minimum-spanning-tree implementation.

What it does
------------
1. Takes C++ source files (default: main.cpp next to this script).
2. Computes an MD5 hash of every C++ file of the project and one aggregate MD5.
3. Compiles those sources into an executable.
4. Implements the *same* observable contract in Python -- read a vertex-name
   line followed by an adjacency matrix, run Kruskal with a disjoint-set union,
   and return the MST edges (sorted by name) plus the total weight -- this is
   the reference oracle.
5. Generates random connected graphs and runs the compiled executable as a
   subprocess, feeding each graph on stdin, then compares the printed MST with
   the oracle.
6. Executes 10 default boundary examples, 3 rejection tests and ~1000 generated
   graphs, then writes a pass/fail report.

Usage
-----
    python3 test.py                         # hash + compile + fuzz main.cpp
    python3 test.py main.cpp graph.cpp      # explicit file set
    python3 test.py --seed 7                # reproducible corpus
    python3 test.py --runs 5000             # more fuzz runs
    python3 test.py --no-build              # test an already built executable
    python3 test.py --binary ./main         # same, explicit executable

Exit status: 0 = all checks passed, 1 = at least one error, 2 = setup problem.
Only the Python standard library is used.
"""

import argparse
import datetime
import hashlib
import os
import random
import shutil
import subprocess
import sys

IS_WINDOWS = os.name == "nt"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

CPP_EXTENSIONS = (".cpp", ".cc", ".cxx", ".c++", ".cp")
HEADER_EXTENSIONS = (".h", ".hpp", ".hh", ".hxx", ".h++", ".inl", ".ipp")
HASH_EXTENSIONS = CPP_EXTENSIONS + HEADER_EXTENSIONS


# ---------------------------------------------------------------------------
# File naming and hashing
# ---------------------------------------------------------------------------


def executable_name(base):
    return base + (".exe" if IS_WINDOWS else "")


def default_source_path():
    return os.path.join(SCRIPT_DIR, "main.cpp")


def default_output_path(source):
    return os.path.join(os.path.dirname(source), executable_name("main"))


def normalize_newlines(text):
    return text.replace("\r\n", "\n").replace("\r", "\n")


def format_command(parts):
    return " ".join(parts)


def relative_path(path, base_dir):
    try:
        return os.path.relpath(path, base_dir)
    except ValueError:
        return path


def collect_cpp_files(sources, extra_files):
    paths = list(sources)
    for path in list(paths):
        directory = os.path.dirname(path)
        if not os.path.isdir(directory):
            continue
        for name in os.listdir(directory):
            candidate = os.path.join(directory, name)
            if os.path.isfile(candidate) and name.lower().endswith(HASH_EXTENSIONS):
                if candidate not in paths:
                    paths.append(candidate)
    for path in extra_files:
        if path not in paths:
            paths.append(path)
    return paths


def md5_of_file(path, chunk_size=65536):
    digest = hashlib.md5()
    size = 0
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def hash_files(paths, base_dir):
    entries = []
    for path in sorted(set(paths)):
        file_md5, size = md5_of_file(path)
        entries.append((relative_path(path, base_dir), file_md5, size))
    return entries


def aggregate_md5(entries):
    digest = hashlib.md5()
    for relative, file_md5, _size in sorted(entries):
        digest.update(("%s:%s\n" % (relative, file_md5)).encode("utf-8"))
    return digest.hexdigest()


# ---------------------------------------------------------------------------
# Compiler discovery and build
# ---------------------------------------------------------------------------

GCC_COMPILERS = ("g++", "clang++", "c++")
MSVC_COMPILERS = ("cl", "clang-cl")


def find_compiler(requested=None):
    if requested:
        if requested in MSVC_COMPILERS or os.path.basename(requested) in MSVC_COMPILERS:
            return requested, "msvc"
        return requested, "gcc"
    for name in GCC_COMPILERS:
        path = shutil.which(name)
        if path:
            return path, "gcc"
    for name in MSVC_COMPILERS:
        path = shutil.which(name)
        if path:
            return path, "msvc"
    return None, None


def build_executable(compiler, flags, sources, output, kind="gcc", timeout=180):
    if kind == "msvc":
        command = [compiler, "/nologo", "/std:c++14", "/Zi"] + flags + list(sources) + ["/Fe:" + output]
    else:
        command = [compiler] + flags + list(sources) + ["-o", output]
    try:
        proc = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return command, None, "", "compilation timed out"
    except OSError as exc:
        return command, None, "", str(exc)
    return command, proc.returncode, proc.stdout, proc.stderr


# ---------------------------------------------------------------------------
# Reference oracle
# ---------------------------------------------------------------------------
# The readable reference implementation (Kruskal + union-find) and the generator
# that produced the obfuscated function below live in kruskal.py.
# Regenerate with:    python3 kruskal.py --write
# Prove it matches:   python3 kruskal.py --verify

# --- BEGIN GENERATED (kruskal.py) ---
def expected_for(_da):
    _c9="\x0a"
    _7e="\x30\x31\x32\x33\x34\x35\x36\x37\x38\x39"
    _oz="\x20"
    _dk="\x65\x6d\x70\x74\x79\x20\x69\x6e\x70\x75\x74"
    _o9="\x64\x75\x70\x6c\x69\x63\x61\x74\x65\x20\x76\x65\x72\x74\x65\x78\x3a\x20"
    _9o="\x69\x6e\x76\x61\x6c\x69\x64\x20\x6d\x61\x74\x72\x69\x78"
    _e8="\x69\x6e\x76\x61\x6c\x69\x64\x20\x77\x65\x69\x67\x68\x74\x3a\x20"
    _u1="\x67\x72\x61\x70\x68\x20\x69\x73\x20\x64\x69\x73\x63\x6f\x6e\x6e\x65\x63\x74\x65\x64"
    _h8="\x6f\x6b"
    _if="\x65\x72\x72\x6f\x72"
    _vr=_da.split(_c9)
    _2e=_vr[0].split()
    _sg=len(_2e)
    if _sg==0:return (_if,_dk)
    for _fz in range(_sg):
        for _39 in range(_fz+1,_sg):
            if _2e[_fz]==_2e[_39]:return (_if,_o9+_2e[_fz])
    if len(_vr)<_sg+1:return (_if,_9o)
    _ve=[]
    for _fz in range(_sg):
        _sc=_vr[_fz+1].split()
        if len(_sc)!=_sg:return (_if,_9o)
        _as=[]
        for _iz in _sc:
            if _iz==_oz or not all(_u7 in _7e for _u7 in _iz):return (_if,_e8+_iz)
            _j0=int(_iz)
            if _j0>1023:return (_if,_e8+_iz)
            _as.append(_j0)
        _ve.append(_as)
    _3e=[]
    for _fz in range(_sg):
        for _39 in range(_fz+1,_sg):
            if _ve[_fz][_39]>0:_3e.append((_fz,_39,_ve[_fz][_39]))
    _3e.sort(key=lambda _s6:(_s6[2],_s6[0],_s6[1]))
    _cz=list(range(_sg))
    def _7q(_fo):
        while _cz[_fo]!=_fo:_cz[_fo]=_cz[_cz[_fo]];_fo=_cz[_fo]
        return _fo
    _um=[]
    _dg=0
    for _x1,_7c,_4l in _3e:
        _v0=_7q(_x1);_k4=_7q(_7c)
        if _v0!=_k4:_cz[_v0]=_k4;_um.append((_x1,_7c));_dg+=_4l
    if len(_um)!=_sg-1:return (_if,_u1)
    _4m=[]
    for _x1,_7c in _um:
        _fy=_2e[_x1];_f6=_2e[_7c]
        if _fy>_f6:_fy,_f6=_f6,_fy
        _4m.append(_fy+_oz+_f6)
    _4m.sort()
    _4m.append(str(_dg))
    return (_h8,_4m)

# --- END GENERATED (kruskal.py) ---


# ---------------------------------------------------------------------------
# Target program interaction
# ---------------------------------------------------------------------------

TARGET_HEADER = "\n\n"


def parse_target_output(stdout):
    """
    Extract the result lines from the target's stdout.

    main.cpp prints: <echo of every input line> + blank line + the MST edges
    (one "u v" per line) followed by the total weight on the last line.
    Returns the list of result lines, or None if the shape is wrong.
    """
    stdout = normalize_newlines(stdout)
    marker = stdout.find(TARGET_HEADER)
    if marker == -1:
        return None
    tail = stdout[marker + len(TARGET_HEADER):].strip()
    if tail == "":
        return None
    return [line.strip() for line in tail.split("\n") if line.strip() != ""]


def run_target(binary, expression, timeout):
    """Run the target once, feeding the multi-line input on stdin."""
    try:
        proc = subprocess.run(
            [binary],
            input=expression + "\n",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "returncode": None, "stdout": "", "stderr": ""}
    except OSError as exc:
        raise RuntimeError("cannot execute %s: %s" % (binary, exc))

    return {
        "status": "ran",
        "returncode": proc.returncode,
        "stdout": normalize_newlines(proc.stdout),
        "stderr": normalize_newlines(proc.stderr),
    }


def check_case(binary, expression, timeout):
    """
    Compare the target against the oracle for one input.

    Returns (category, expected, actual); category is None when the case passed.
    """
    kind, expected = expected_for(expression)
    result = run_target(binary, expression, timeout)

    if result["status"] == "timeout":
        return ("timeout", expected, "no answer within %gs" % timeout)

    returncode = result["returncode"]
    stdout = result["stdout"]
    stderr = result["stderr"].strip()

    if returncode < 0:
        return ("crash", expected, "killed by signal %d" % -returncode)

    if kind == "error":
        # The oracle rejects this input: the target has to reject it too.
        if returncode == 0:
            return (
                "not_rejected",
                expected,
                "exit=0, stdout=%r (expected rejection: %s)" % (stdout.strip(), expected),
            )
        if stderr == "":
            return ("silent_rejection", expected, "exit=%d but stderr is empty" % returncode)
        return (None, expected, "exit=%d, stderr=%r" % (returncode, stderr))

    # Oracle accepts the input: the target must print the identical MST.
    if returncode != 0:
        return (
            "nonzero_exit",
            expected,
            "exit=%d, stderr=%r" % (returncode, stderr or stdout.strip()),
        )

    actual = parse_target_output(stdout)
    if actual is None:
        return ("bad_format", expected, "unparsable stdout=%r" % stdout)

    if actual != expected:
        return ("mismatch", expected, actual)

    if stderr != "":
        return ("unexpected_stderr", expected, "stderr=%r" % stderr)

    return (None, expected, actual)


# ---------------------------------------------------------------------------
# Corpus
# ---------------------------------------------------------------------------

DEFAULT_BOUND_TESTS = [
    "A B C\n0 3 1\n3 0 2\n1 2 0",
    "X\n0",
    "A B\n0 5\n5 0",
    "A B C\n0 1 2\n1 0 3\n2 3 0",
    "A B C D\n0 1 2 3\n1 0 4 5\n2 4 0 6\n3 5 6 0",
    "a b c d e\n0 1 2 3 4\n1 0 5 6 7\n2 5 0 8 9\n3 6 8 0 10\n4 7 9 10 0",
    "p q\n0 7\n7 0",
    "n1 n2 n3\n0 10 20\n10 0 30\n20 30 0",
    "u v w\n0 5 1\n5 0 2\n1 2 0",
    "s t u v\n0 3 0 1\n3 0 2 0\n0 2 0 4\n1 0 4 0",
]

REJECTION_TESTS = [
    "A B C D\n0 1 0 0\n1 0 0 0\n0 0 0 2\n0 0 2 0",  # disconnected
    "A B\n0 -1\n-1 0",                                # invalid weight
    "A A\n0 1\n1 0",                                  # duplicate vertex
]


def random_graph(rng, max_vertices=12):
    n = rng.randint(1, max_vertices)
    letters = "abcdefghijklmnopqrstuvwxyz"
    names = []
    seen = set()
    while len(names) < n:
        name = "".join(rng.choice(letters) for _ in range(rng.randint(1, 3)))
        if name not in seen:
            seen.add(name)
            names.append(name)

    matrix = [[0] * n for _ in range(n)]
    # A random spanning tree guarantees connectivity.
    for i in range(1, n):
        j = rng.randrange(i)
        w = rng.randint(1, 1023)
        matrix[i][j] = w
        matrix[j][i] = w
    # Extra edges.
    for i in range(n):
        for j in range(i + 1, n):
            if matrix[i][j] == 0 and rng.random() < 0.3:
                w = rng.randint(1, 1023)
                matrix[i][j] = w
                matrix[j][i] = w

    edge_count = sum(1 for i in range(n) for j in range(i + 1, n) if matrix[i][j] > 0)
    lines = [" ".join(names)] + [" ".join(str(x) for x in row) for row in matrix]
    return "\n".join(lines), n, edge_count


def random_input(rng, max_vertices=12):
    expression, vertices, edges = random_graph(rng, max_vertices)
    return expression, vertices, edges


CATEGORY_LABELS = {
    "mismatch": "wrong MST output",
    "not_rejected": "invalid input accepted (exit 0)",
    "silent_rejection": "rejected without a stderr message",
    "nonzero_exit": "valid input rejected (non-zero exit)",
    "bad_format": "stdout does not follow the echo + blank + result contract",
    "unexpected_stderr": "valid input produced stray stderr output",
    "timeout": "target did not finish in time",
    "crash": "target crashed (signal)",
}


def flatten_input(expression):
    return expression.replace("\n", " / ")


def flatten_result(lines):
    return ", ".join(lines) if lines else "(empty)"


# ---------------------------------------------------------------------------
# Report and main
# ---------------------------------------------------------------------------


def write_report(path, lines):
    with open(path, "w") as handle:
        handle.write("\n".join(lines) + "\n")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Hash and compile C++ sources, then fuzz the executable against a Python oracle."
    )
    parser.add_argument("sources", nargs="*", metavar="FILE", help="C++ files to hash and compile (default: main.cpp).")
    parser.add_argument("--compiler", default=None, help="C++ compiler: a path or name (g++, clang++, c++, cl, clang-cl).")
    parser.add_argument("--cxxflags", default="-std=c++11 -g", help="compiler flags, GCC-style (default: '-std=c++11 -g').")
    parser.add_argument("--std", default=None, help="C++ standard, e.g. c++11, c++17.")
    parser.add_argument("--output", default=None, help="executable to produce (default: main[.exe] next to the first source).")
    parser.add_argument("--no-build", action="store_true", help="do not compile; test the existing executable.")
    parser.add_argument("--binary", default=None, help="existing executable to test (implies --no-build).")
    parser.add_argument("--runs", type=int, default=1000, help="number of fuzz runs (default: 1000).")
    parser.add_argument("--seed", type=int, default=20261021, help="random seed (default: 20261021).")
    parser.add_argument("--max-vertices", type=int, default=12, help="max generated vertex count.")
    parser.add_argument("--timeout", type=float, default=5.0, help="per-run timeout in seconds.")
    parser.add_argument("--max-examples", type=int, default=10, help="failure examples kept in the report.")
    parser.add_argument("--report", default="fuzz_report.md", help="report file to write.")
    args = parser.parse_args(argv)

    # --- resolve the C++ inputs -------------------------------------------
    sources = [os.path.abspath(path) for path in args.sources]
    if not sources:
        default_source = default_source_path()
        if os.path.isfile(default_source):
            sources = [default_source]
        elif not args.no_build and not args.binary:
            sys.stderr.write("error: no C++ source file given and %s was not found\nusage: python test.py main.cpp\n" % default_source)
            return 2

    for path in sources:
        if not os.path.isfile(path):
            sys.stderr.write("error: source file not found: %s\n" % path)
            return 2

    compile_sources = [path for path in sources if not path.lower().endswith(HEADER_EXTENSIONS)]
    if not compile_sources and not (args.no_build or args.binary):
        sys.stderr.write("error: no compilable C++ source given (only headers were listed)\n")
        return 2

    # --- hash every C++ file of the project --------------------------------
    hash_inputs = collect_cpp_files(sources, [])
    hash_entries = hash_files(hash_inputs, SCRIPT_DIR)
    sources_md5 = aggregate_md5(hash_entries)

    # --- obtain the executable under test ----------------------------------
    build_command = None
    target = None

    if args.binary:
        if not os.path.isfile(args.binary):
            sys.stderr.write("error: executable not found: %s\n" % args.binary)
            return 2
        target = os.path.abspath(args.binary)
    elif args.no_build:
        candidate = args.output or default_output_path(compile_sources[0] if compile_sources else sources[0])
        if not os.path.isfile(candidate):
            sys.stderr.write("error: --no-build was given but no executable exists at %s\n" % os.path.abspath(candidate))
            return 2
        target = os.path.abspath(candidate)
    else:
        compiler, kind = find_compiler(args.compiler)
        if compiler is None:
            sys.stderr.write("error: no C++ compiler found (looked for g++, clang++, c++, cl, clang-cl on PATH)\n")
            return 2

        flags = args.cxxflags.split()
        if args.std:
            wanted = args.std.strip()
            replaced = False
            for position, flag in enumerate(flags):
                if flag.lower().startswith(("-std=", "--std=", "/std:")):
                    flags[position] = "-std=" + wanted
                    replaced = True
            if not replaced:
                flags.append("-std=" + wanted)

        output = os.path.abspath(args.output) if args.output else default_output_path(compile_sources[0])
        build_command, returncode, compiler_out, compiler_err = build_executable(compiler, flags, compile_sources, output, kind=kind)

        if returncode is None:
            sys.stderr.write("error: could not run %s: %s\n" % (compiler, compiler_err))
            return 2
        if returncode != 0:
            sys.stderr.write("error: compilation failed (exit %d)\n  %s\n" % (returncode, format_command(build_command)))
            if compiler_out.strip():
                sys.stderr.write(compiler_out)
            sys.stderr.write(compiler_err)
            return 2
        target = output

    if not IS_WINDOWS and not os.access(target, os.X_OK):
        sys.stderr.write("error: target is not executable: %s\nfix it with: chmod +x %s\n" % (target, target))
        return 2

    target_md5, target_size = md5_of_file(target)

    rng = random.Random(args.seed)
    started = datetime.datetime.now()

    failures = []
    counts = {}
    corpus_stats = {"bound": 0, "rejection": 0, "fuzz": 0}
    vertex_sum = 0
    vertex_max = 0
    edge_sum = 0
    edge_max = 0

    def record(corpus, expression, category, expected, actual):
        if category is None:
            return
        failures.append((corpus, expression, category, expected, actual))
        counts[category] = counts.get(category, 0) + 1

    # --- default boundary tests -------------------------------------------
    bound_results = []
    for expression in DEFAULT_BOUND_TESTS:
        category, expected, actual = check_case(target, expression, args.timeout)
        corpus_stats["bound"] += 1
        bound_results.append((expression, category, expected, actual))
        record("bound", expression, category, expected, actual)

    # --- rejection tests ---------------------------------------------------
    rejection_results = []
    for expression in REJECTION_TESTS:
        category, expected, actual = check_case(target, expression, args.timeout)
        corpus_stats["rejection"] += 1
        rejection_results.append((expression, category, expected, actual))
        record("rejection", expression, category, expected, actual)

    # --- fuzzing -----------------------------------------------------------
    for _ in range(args.runs):
        expression, vertices, edges = random_input(rng, max_vertices=args.max_vertices)
        vertex_sum += vertices
        vertex_max = max(vertex_max, vertices)
        edge_sum += edges
        edge_max = max(edge_max, edges)
        category, expected, actual = check_case(target, expression, args.timeout)
        corpus_stats["fuzz"] += 1
        record("fuzz", expression, category, expected, actual)

    vertex_avg = (vertex_sum / args.runs) if args.runs else 0.0
    edge_avg = (edge_sum / args.runs) if args.runs else 0.0

    finished = datetime.datetime.now()
    elapsed = (finished - started).total_seconds()

    total_runs = corpus_stats["bound"] + corpus_stats["rejection"] + corpus_stats["fuzz"]
    total_errors = len(failures)
    passed = total_errors == 0

    # --- console output ----------------------------------------------------
    print("Kruskal MST fuzzer")
    print("  C++ files     : %d hashed" % len(hash_entries))
    for relative, file_md5, size in hash_entries:
        print("      %-42s %s  (%d B)" % (relative, file_md5, size))
    print("  MD5 (all C++) : %s" % sources_md5)
    if build_command:
        print("  build         : %s" % format_command(build_command))
    else:
        print("  build         : skipped (using existing executable)")
    print("  target        : %s" % target)
    print("  target MD5    : %s  (%d B)" % (target_md5, target_size))
    print("  seed          : %d   (reproducible corpus)" % args.seed)
    print("  bound tests   : %d" % corpus_stats["bound"])
    print("  rejection test: %d" % corpus_stats["rejection"])
    print("  fuzz runs     : %d" % corpus_stats["fuzz"])
    print("  vertices      : avg %.2f, max %d" % (vertex_avg, vertex_max))
    print("  edges         : avg %.2f, max %d" % (edge_avg, edge_max))
    print("  total runs    : %d" % total_runs)
    print("  errors        : %d" % total_errors)
    print("  elapsed       : %.2fs" % elapsed)
    print("")
    print("Bound test examples:")
    for expression, category, expected, actual in bound_results:
        if category is None:
            print("  [PASS] %-40s -> %s" % (flatten_input(expression), flatten_result(actual)))
        else:
            print("  [FAIL] %-40s -> %s (%s)" % (flatten_input(expression), category, actual))
    print("")
    if counts:
        print("Error breakdown:")
        for category in sorted(counts):
            print("  %-18s %d  (%s)" % (category, counts[category], CATEGORY_LABELS.get(category, "")))
        print("")
        print("First failures:")
        for corpus, expression, category, expected, actual in failures[: args.max_examples]:
            print("  [%s] %s" % (corpus, flatten_input(expression)))
            print("      expected: %s" % (expected,))
            print("      actual  : %s" % (actual,))
        print("")
    print("RESULT: %s" % ("PASS - target matches the reference implementation" if passed else "FAIL - %d error(s) found" % total_errors))

    # --- report file -------------------------------------------------------
    report = []
    report.append("# Kruskal MST fuzzing report")
    report.append("")
    report.append("- Generated: %s" % finished.strftime("%Y-%m-%d %H:%M:%S"))
    report.append("- Platform: `%s` (executable suffix `%s`)" % (sys.platform, ".exe" if IS_WINDOWS else "(none)"))
    report.append("- **MD5 of all C++ files: `%s`** (%d files)" % (sources_md5, len(hash_entries)))
    report.append("- Executable: `%s`" % relative_path(target, SCRIPT_DIR))
    report.append("- Executable MD5: `%s` (%d bytes)" % (target_md5, target_size))
    if build_command:
        report.append("- Compiled with: `%s`" % format_command(build_command))
    else:
        report.append("- Compilation skipped (`--no-build`), an existing executable was tested")
    report.append("- Reference: Python oracle implementing the same contract (adjacency matrix -> Kruskal MST)")
    report.append("- Random seed: `%d` (re-run with `--seed %d` to reproduce)" % (args.seed, args.seed))
    report.append("- Fuzz runs requested: %d (max vertices %d)" % (args.runs, args.max_vertices))
    report.append("- Generated graphs: avg vertices %.2f (max %d), avg edges %.2f (max %d)" % (vertex_avg, vertex_max, edge_avg, edge_max))
    report.append("- Per-run timeout: %gs" % args.timeout)
    report.append("- Duration: %.2fs" % elapsed)
    report.append("")
    report.append("## Verdict")
    report.append("")
    report.append("**%s**" % ("PASS" if passed else "FAIL"))
    report.append("")
    report.append("| Metric | Value |")
    report.append("| --- | --- |")
    report.append("| Total executions | %d |" % total_runs)
    report.append("| 10 default bound examples | %d |" % corpus_stats["bound"])
    report.append("| Rejection (error handling) tests | %d |" % corpus_stats["rejection"])
    report.append("| Random fuzz runs | %d |" % corpus_stats["fuzz"])
    report.append("| Average vertices | %.2f |" % vertex_avg)
    report.append("| Max vertices | %d |" % vertex_max)
    report.append("| Average edges | %.2f |" % edge_avg)
    report.append("| Max edges | %d |" % edge_max)
    report.append("| Errors found | **%d** |" % total_errors)
    report.append("| Pass rate | %.2f%% |" % (100.0 * (total_runs - total_errors) / total_runs if total_runs else 0.0))
    report.append("")
    report.append("## C++ files hashed (MD5)")
    report.append("")
    report.append("Aggregate MD5 of all C++ files: **`%s`**" % sources_md5)
    report.append("")
    report.append("| File | Size (bytes) | MD5 |")
    report.append("| --- | --- | --- |")
    for relative, file_md5, size in hash_entries:
        report.append("| `%s` | %d | `%s` |" % (relative, size, file_md5))
    report.append("")
    report.append("| Artifact | Size (bytes) | MD5 |")
    report.append("| --- | --- | --- |")
    report.append("| `%s` (executable) | %d | `%s` |" % (relative_path(target, SCRIPT_DIR), target_size, target_md5))
    report.append("")
    report.append("## Default bound test examples")
    report.append("")
    report.append("| # | Input | Expected | Target | Result |")
    report.append("| --- | --- | --- | --- | --- |")
    for position, (expression, category, expected, actual) in enumerate(bound_results, 1):
        if category is None:
            result_text = "PASS"
            expected_text = flatten_result(expected)
            actual_text = flatten_result(actual)
        else:
            result_text = "FAIL (%s)" % category
            expected_text = str(expected)
            actual_text = str(actual)
        report.append("| %d | `%s` | `%s` | `%s` | %s |"
                      % (position, flatten_input(expression), expected_text, actual_text, result_text))
    report.append("")
    report.append("## Error handling tests")
    report.append("")
    report.append("| Input | Expected | Result |")
    report.append("| --- | --- | --- |")
    for expression, category, expected, actual in rejection_results:
        expected_text = "reject: %s" % expected
        result_text = "PASS (exit non-zero)" if category is None else "FAIL (%s)" % category
        report.append("| `%s` | %s | %s |" % (flatten_input(expression), expected_text, result_text))
    report.append("")
    report.append("## Error breakdown")
    report.append("")
    if counts:
        report.append("| Category | Count | Meaning |")
        report.append("| --- | --- | --- |")
        for category in sorted(counts):
            report.append("| `%s` | %d | %s |" % (category, counts[category], CATEGORY_LABELS.get(category, "")))
    else:
        report.append("No errors: every execution matched the reference implementation.")
    report.append("")
    if failures:
        report.append("## Failure examples (first %d)" % min(args.max_examples, len(failures)))
        report.append("")
        for corpus, expression, category, expected, actual in failures[: args.max_examples]:
            report.append("- **%s** [%s]" % (category, corpus))
            report.append("  - input: `%s`" % flatten_input(expression))
            report.append("  - expected: `%s`" % (expected,))
            report.append("  - actual: `%s`" % (actual,))
        report.append("")
    report.append("## Notes")
    report.append("")
    report.append("- The MD5 hashes cover every C++ file of the project: the listed sources and all `.cpp`/`.hpp`/`.h` files next to them.")
    report.append("  The aggregate hash is computed from the sorted `<path>:<md5>` lines, so it changes whenever any file changes, is added, removed or renamed,")
    report.append("  and it does not depend on the order the files were listed in or on the absolute path of the project.")
    report.append("- The executable MD5 identifies the exact binary that was tested; it may differ between identical builds on some linkers. The aggregate C++ MD5")
    report.append("  is the stable identity of the sources.")
    report.append("- The oracle re-implements Kruskal's algorithm and the union-find structure (no standard-library equivalent), so it lives in `kruskal.py` and is")
    report.append("  embedded into `test.py` only in obfuscated form.")
    report.append("- The contract: a vertex-name line followed by a symmetric adjacency matrix (0 = no edge, 1..1023 = weight). The undirected edges come from the")
    report.append("  upper triangle; Kruskal sorts them by (weight, index) and grows the MST with a union-find, then the MST edges are printed sorted by name")
    report.append("  followed by the total weight.")
    report.append("- Every fuzz input is a valid connected graph (built from a random spanning tree plus extra edges); malformed or disconnected input is *not*")
    report.append("  generated -- the error paths are exercised only by the fixed rejection tests.")
    report.append("- A passing run means the compiled target agrees with the reference on every bound and fuzz case, with no crash, timeout or stray stderr output.")

    report_path = os.path.abspath(args.report)
    write_report(report_path, report)
    print("Report written to %s" % report_path)

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
