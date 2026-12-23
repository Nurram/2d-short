import unittest
import numpy as np

from tools.edubot_assets import connected_components


class ConnectedComponentsTests(unittest.TestCase):
    def test_finds_two_separate_regions(self):
        mask = np.zeros((12, 16), dtype=bool)
        mask[1:4, 2:5] = True
        mask[7:10, 11:14] = True

        components = connected_components(mask)

        self.assertEqual(len(components), 2)
        self.assertEqual(components[0], (9, 2, 1, 5, 4))
        self.assertEqual(components[1], (9, 11, 7, 14, 10))

    def test_diagonal_pixels_are_connected(self):
        mask = np.zeros((4, 4), dtype=bool)
        mask[1, 1] = True
        mask[2, 2] = True

        components = connected_components(mask)

        self.assertEqual(len(components), 1)
        self.assertEqual(components[0], (2, 1, 1, 3, 3))


if __name__ == "__main__":
    unittest.main()
