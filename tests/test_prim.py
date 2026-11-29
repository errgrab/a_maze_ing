import contextlib
import io
import os
import tempfile
import unittest
from unittest.mock import patch

from app.colours import THEMES
from app.visualizer import print_maze
from mazegen import Direction, PrimMazeGenerator
from mazegen.constants import STEP
from a_maze_ing import build_maze


class PrimMazeGeneratorTests(unittest.TestCase):
    def test_seed_reproduces_a_complete_perfect_maze(self) -> None:
        first = PrimMazeGenerator(8, 6, seed=19)
        second = PrimMazeGenerator(8, 6, seed=19)
        first.generate()
        second.generate()

        self.assertEqual(first.grid, second.grid)
        self.assertEqual(first.solution, second.solution)
        expected_cells = first.width * first.height - len(first.pattern)
        edge_count = sum(
            not first.grid[cell] & int(direction.value)
            for cell in first.grid
            for direction in (Direction.EAST, Direction.SOUTH)
        )
        self.assertEqual(edge_count, expected_cells - 1)

    def test_steps_expose_frontier_and_carved_state(self) -> None:
        gen = PrimMazeGenerator(5, 4, seed=7)
        steps = gen.steps()
        entry = next(steps)
        visited = {entry}

        self.assertEqual(gen.active, entry)
        self.assertTrue(gen.frontier)

        for cell in steps:
            self.assertNotIn(cell, visited)
            self.assertNotIn(cell, gen.frontier)
            self.assertTrue(
                any(
                    (cell[0] + STEP[direction][0],
                     cell[1] + STEP[direction][1]) in visited
                    and not gen.grid[cell] & int(direction.value)
                    for direction in Direction
                )
            )
            visited.add(cell)
            self.assertEqual(gen.active, cell)

        self.assertEqual(len(visited), 20)
        self.assertFalse(gen.frontier)
        with self.assertRaises(RuntimeError):
            list(gen.steps())

    def test_pattern_cells_stay_closed(self) -> None:
        gen = PrimMazeGenerator(11, 7, seed=3)
        carved = list(gen.steps())

        self.assertTrue(gen.pattern)
        self.assertTrue(gen.pattern.isdisjoint(carved))
        self.assertTrue(all(gen.grid[cell] == 0xF for cell in gen.pattern))

    def test_nonperfect_mode_braids_the_prim_maze(self) -> None:
        gen = PrimMazeGenerator(10, 10, seed=19, perfect=False)
        gen.generate()
        expected_cells = gen.width * gen.height - len(gen.pattern)
        edge_count = sum(
            not gen.grid[cell] & int(direction.value)
            for cell in gen.grid
            for direction in (Direction.EAST, Direction.SOUTH)
        )

        self.assertGreater(edge_count, expected_cells - 1)

    def test_frontier_render_uses_selected_palette_colors(self) -> None:
        conf = {"HEIGHT": 2, "WIDTH": 2, "ENTRY": (0, 0), "EXIT": (1, 1)}
        grid = {(row, col): 0xF for row in range(2) for col in range(2)}
        rendered: dict[str, str] = {}

        for theme in THEMES:
            output = io.StringIO()
            with (
                patch("app.visualizer.shutil.get_terminal_size",
                      return_value=os.terminal_size((80, 24))),
                contextlib.redirect_stdout(output),
            ):
                print_maze(
                    grid,
                    conf,
                    theme=theme,
                    frontier=((0, 1),),
                    active=(1, 0),
                )
            rendered[theme] = output.getvalue()
            for key in ("frontier", "frontier_active"):
                color = ";".join(map(str, THEMES[theme][key]))
                self.assertTrue(
                    f"\x1b[38;2;{color}m" in rendered[theme]
                    or f"\x1b[48;2;{color}m" in rendered[theme]
                )

        self.assertNotEqual(rendered["classic"], rendered["vaporwave"])

    def test_application_can_generate_and_export_with_prim(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output_file = os.path.join(directory, "maze.txt")
            conf = {
                "WIDTH": 4,
                "HEIGHT": 3,
                "ENTRY": [0, 0],
                "EXIT": [3, 2],
                "PERFECT": True,
                "OUTPUT_FILE": output_file,
            }
            with patch(
                "app.visualizer.animate_generation",
                side_effect=lambda gen, *_args, **_kwargs: gen.generate(),
            ):
                walls, solution = build_maze(
                    conf, 5, algorithm="prim", theme="vaporwave"
                )

            self.assertEqual(len(walls), 12)
            self.assertEqual(solution[0], (0, 0))
            with open(output_file) as maze_file:
                self.assertIn("--- MAZE HEX ---", maze_file.read())


if __name__ == "__main__":
    unittest.main()
