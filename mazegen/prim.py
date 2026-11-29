"""Randomized Prim maze carver."""

from __future__ import annotations

import random
from collections.abc import Iterator

from mazegen.braiding import braid
from mazegen.constants import STEP, Cell, Direction
from mazegen.generator import MazeGenerator


class PrimMazeGenerator(MazeGenerator):
    """Carve a maze with randomized Prim's algorithm.

    It shares the backtracker's dimension, endpoint, pattern, solution,
    and braiding behavior. ``frontier`` and ``active`` expose the live
    animation state without coupling the engine to a renderer.
    """

    def __init__(
        self,
        width: int,
        height: int,
        seed: int | None = None,
        perfect: bool = True,
        entry: Cell | None = None,
        exit: Cell | None = None,
    ) -> None:
        super().__init__(width, height, seed, perfect, entry, exit)
        self._frontier: set[Cell] = set()
        self._active: Cell | None = None

    @property
    def frontier(self) -> frozenset[Cell]:
        return frozenset(self._frontier)

    @property
    def active(self) -> Cell | None:
        return self._active

    def steps(self) -> Iterator[Cell]:
        """Carve one frontier cell per yield for animated rendering."""
        if self._carved:
            raise RuntimeError(
                "this PrimMazeGenerator already carved its maze; create a "
                "fresh instance (optionally reusing the same seed)"
            )

        rng = random.Random(self.seed)
        visited = {self._entry}
        self._active = self._entry
        self._add_frontier(self._entry, visited)
        yield self._entry

        while self._frontier:
            cell = rng.choice(sorted(self._frontier))
            self._frontier.remove(cell)
            connections = self._visited_neighbours(cell, visited)
            if not connections:
                raise RuntimeError(
                    f"Prim frontier cell has no carved neighbour: {cell}"
                )
            direction, _ = rng.choice(connections)
            self._open_walls(cell, direction)
            visited.add(cell)
            self._active = cell
            self._add_frontier(cell, visited)
            yield cell

        expected = self.width * self.height - len(self._pattern)
        if len(visited) != expected:
            raise RuntimeError(
                "carving left unreachable cells: "
                f"{len(visited)} visited, {expected} expected"
            )
        if not self.perfect:
            braid(self._grid, self.width, self.height, self._pattern, rng)
        self._carved = True

    def _add_frontier(self, cell: Cell, visited: set[Cell]) -> None:
        for direction in Direction:
            drow, dcol = STEP[direction]
            neighbour = (cell[0] + drow, cell[1] + dcol)
            if (
                0 <= neighbour[0] < self.height
                and 0 <= neighbour[1] < self.width
                and neighbour not in visited
                and neighbour not in self._pattern
            ):
                self._frontier.add(neighbour)

    def _visited_neighbours(
        self, cell: Cell, visited: set[Cell]
    ) -> list[tuple[Direction, Cell]]:
        connections: list[tuple[Direction, Cell]] = []
        for direction in Direction:
            drow, dcol = STEP[direction]
            neighbour = (cell[0] + drow, cell[1] + dcol)
            if neighbour in visited:
                connections.append((direction, neighbour))
        return connections
