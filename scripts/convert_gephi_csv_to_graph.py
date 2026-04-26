#!/usr/bin/env python3
import csv
from pathlib import Path

import networkx as nx


ROOT = Path("/Users/mac/Desktop/luckin")
GEPHI_DIR = ROOT / "data" / "processed" / "gephi"
NODES_CSV = GEPHI_DIR / "nodes.csv"
EDGES_CSV = GEPHI_DIR / "edges.csv"
GEXF_OUT = GEPHI_DIR / "network.gexf"
GRAPHML_OUT = GEPHI_DIR / "network.graphml"


def load_nodes(path: Path):
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def load_edges(path: Path):
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def build_graph(nodes, edges):
    graph = nx.Graph()

    for row in nodes:
        node_id = row["Id"]
        attrs = {
            "label": row["Label"],
            "category": row["Category"],
            "frequency": int(row["Frequency"]),
            "platform_hint": row["PlatformHint"],
        }
        graph.add_node(node_id, **attrs)

    for row in edges:
        graph.add_edge(
            row["Source"],
            row["Target"],
            weight=int(row["Weight"]),
            edge_type=row["EdgeType"],
            platform_hint=row["PlatformHint"],
        )

    return graph


def main():
    nodes = load_nodes(NODES_CSV)
    edges = load_edges(EDGES_CSV)
    graph = build_graph(nodes, edges)

    nx.write_gexf(graph, GEXF_OUT)
    nx.write_graphml(graph, GRAPHML_OUT)

    print(f"nodes={graph.number_of_nodes()}")
    print(f"edges={graph.number_of_edges()}")
    print(f"gexf={GEXF_OUT}")
    print(f"graphml={GRAPHML_OUT}")


if __name__ == "__main__":
    main()
