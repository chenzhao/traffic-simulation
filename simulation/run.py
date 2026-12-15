"""Run a small example by default. Use --full for the original sweep."""

import argparse
import csv
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from road import network


def cases(group, full):
    if group == "incident":
        if not full:
            return [(5700, 5, 810, 201)]
        return (
            (q, m, t, 201 + i)
            for q, m in product((3000, 4800, 5200, 5500, 5700, 6000), (5, 10, 20))
            for i, t in enumerate((810, 900, 1130, 1440, 1800))
        )
    if group == "grid":
        return (
            product(range(6000, 7501, 100), range(0, 31, 5), range(201, 221))
            if full
            else [(6200, 10, 201)]
        )
    arms = ("pulse", "buffer") if group == "phantom" else ("free", "meter")
    return product(
        (3000, 4800, 5700) if full else (5700,),
        range(201, 211) if full else (201,),
        arms,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment", choices=["phantom", "ramp", "grid", "incident"])
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    group = args.experiment
    destination = Path("output") / (group + ("-full" if args.full else "-example") + ".csv")
    destination.parent.mkdir(exist_ok=True)
    import grid
    import libsumo as sumo
    import paired

    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        network(folder, group)
        writer = None
        pending = destination.with_suffix(".partial.csv")
        with pending.open("w", newline="") as stream:
            for case in cases(group, args.full):
                try:
                    if group == "incident":
                        import incident

                        rows = incident.simulate(folder, *case)
                    elif group == "grid":
                        rows = [grid.simulate(folder, *case)]
                    else:
                        q, seed, arm = case
                        metrics = paired.simulate(folder, group, q, seed, arm)
                        rows = [dict(q=q, seed=seed, arm=arm, **metrics)]
                finally:
                    if sumo.isLoaded():
                        sumo.close()
                if writer is None:
                    writer = csv.DictWriter(stream, list(rows[0]))
                    writer.writeheader()
                writer.writerows(rows)
                stream.flush()
                print(group, *case, flush=True)
        pending.replace(destination)
        print(destination)


if __name__ == "__main__":
    main()
