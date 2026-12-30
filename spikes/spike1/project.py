# /// script
# requires-python = ">=3.12"
# dependencies = ["networkx>=3.3", "numpy>=2", "scipy>=1.13", "matplotlib>=3.9"]
# ///
"""SPIKE: project Lean proof structure into numpy/scipy/networkx and draw it."""
import json, textwrap
import networkx as nx
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

graphs = {}
for line in open("kernel.out"):
    if line.startswith("GLASSBOX_JSON"):
        d = json.loads(line.split(" ", 1)[1])
        graphs[d["name"]] = d

def to_nx(d):
    G = nx.DiGraph(name=d["name"])
    for n in d["nodes"]:
        G.add_node(n["id"], **n)
    G.add_edges_from(map(tuple, d["edges"]))
    return G

# Rewrite motif: lemma -> congrArg -> id -> Eq.mpr  ==>  one "rw lemma" step.
NOISE = {"congrArg", "id"}
def collapse(G):
    H = G.copy()
    for n in list(H.nodes):
        if H.nodes[n]["rule"] in NOISE:
            for p in H.predecessors(n):
                for s in H.successors(n):
                    H.add_edge(p, s)
            H.remove_node(n)
    for n in list(H.nodes):  # name Eq.mpr after the lemma it transports along
        if H.nodes[n]["rule"] == "Eq.mpr":
            lem = [H.nodes[p]["rule"] for p in H.predecessors(n) if H.nodes[p]["kind"] == "step" and H.nodes[p]["rule"] != "Eq.mpr" and H.nodes[p]["rule"] != "Decidable.byContradiction"]
            H.nodes[n]["rule"] = "rewrite"
    return H

def report(G):
    A = nx.to_numpy_array(G, nodelist=sorted(G.nodes), dtype=int)
    premises = [n for n in G if G.nodes[n]["kind"] == "premise"]
    sinks = [n for n in G if G.out_degree(n) == 0]
    gens = list(nx.topological_generations(G))
    print(f"\n== {G.graph['name']}: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    print("  premises:", [(n, G.nodes[n]['rule']) for n in premises])
    print("  results (sinks):", [(n, G.nodes[n]['claim'][:60]) for n in sinks])
    print("  longest path length:", nx.dag_longest_path_length(G), " generations (partial-order levels):", len(gens))
    print("  adjacency matrix shape", A.shape, "nnz", int(A.sum()))
    for n in G:
        if G.nodes[n]["kind"] == "step":
            used = [G.nodes[a]["rule"] for a in nx.ancestors(G, n) if G.nodes[a]["kind"] == "premise"]
            if used: print(f"  node {n} ({G.nodes[n]['rule']}) depends on premises {used}")
    return A

def draw(ax, G, title):
    gens = list(nx.topological_generations(G))
    for i, g in enumerate(gens):
        for n in g: G.nodes[n]["layer"] = i
    pos = nx.multipartite_layout(G, subset_key="layer", align="horizontal")
    pos = {n: (x, -y) for n, (x, y) in pos.items()}
    color = {"premise": "#f4a261", "step": "#8ecae6", "intro": "#b7e4c7"}
    nx.draw_networkx_edges(G, pos, ax=ax, arrows=True, arrowsize=10, edge_color="#666")
    nx.draw_networkx_nodes(G, pos, ax=ax, node_color=[color[G.nodes[n]["kind"]] for n in G], node_size=900)
    labels = {n: textwrap.fill(G.nodes[n]["rule"].replace("hyp:", "").split("._@")[0], 14) for n in G}
    nx.draw_networkx_labels(G, pos, labels, ax=ax, font_size=6)
    ax.set_title(title, fontsize=9); ax.axis("off")

Gc, Gg = to_nx(graphs["chain"]), to_nx(graphs["gauss"])
for G in (Gc, Gg, collapse(Gg)):
    report(G)

fig, axes = plt.subplots(1, 3, figsize=(18, 9))
draw(axes[0], Gc, "chain — kernel proof steps\n(orange = premise, blue = step, green = discharge)")
draw(axes[1], Gg, f"gauss — kernel proof steps ({Gg.number_of_nodes()} nodes;\nraw kernel term = {graphs['gauss']['kernelTermNodes']} nodes)")
Gk = collapse(Gg)
draw(axes[2], Gk, f"gauss — rewrite motifs collapsed ({Gk.number_of_nodes()} nodes)")
fig.tight_layout(); fig.savefig("proof_graphs.png", dpi=140)
print("\nwrote proof_graphs.png")
