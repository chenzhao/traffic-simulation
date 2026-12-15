"""Build a 12 km motorway and three lane counters in a temporary directory."""

import os
import shutil
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as E


def write_xml(path, root):
    E.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def network(p, g):
    n, e, c = map(E.Element, ["nodes", "edges", "connections"])
    for i in range(61):
        E.SubElement(n, "node", id=f"n{i}", x=str(200 * i), y="0", type="priority")

    def edge(id, u, v, num, length):
        E.SubElement(
            e,
            "edge",
            id=id,
            numLanes=str(num),
            speed="33.333333333",
            length=str(length),
            **{"from": u, "to": v},
        )

    def link(a, b, l, k):
        E.SubElement(c, "connection", fromLane=str(l), toLane=str(k), **{"from": a, "to": b})

    aux = lambda i: int(g == "ramp" and i in (40, 41))
    for i in range(60):
        edge(f"e{i}", f"n{i}", f"n{i + 1}", 3 + aux(i), 200)
        if i:
            for j in range(3):
                link(f"e{i - 1}", f"e{i}", j + aux(i - 1), j + aux(i))
    if g == "ramp":
        E.SubElement(n, "node", id="in", x="7005", y="-100", type="priority")
        edge("r", "in", "n40", 1, 1000)
        link("r", "e40", 0, 0)
        link("e40", "e41", 0, 0)
    for t in [n, e, c]:
        write_xml(p / (t.tag + ".xml"), t)
    subprocess.run(
        [
            shutil.which("netconvert", path=str(Path(sys.executable).parent)) or "netconvert",
            "-n",
            "nodes.xml",
            "-e",
            "edges.xml",
            "-x",
            "connections.xml",
            "--no-internal-links",
            "--no-turnarounds",
            "--precision",
            "6",
            "-o",
            "road.xml",
        ],
        cwd=p,
        check=True,
        stdout=subprocess.DEVNULL,
    )
    net = E.parse(p / "road.xml")
    assert len(net.findall("connection")) == 177 + 2 * (g == "ramp")
    a = E.Element("additional")
    for j in range(3):
        E.SubElement(
            a,
            "inductionLoop",
            id=str(j),
            lane=f"e{30 if g == 'grid' else 55}_{j}",
            pos="0.1",
            period="10",
            file=os.devnull,
        )
    write_xml(p / "loops.xml", a)
