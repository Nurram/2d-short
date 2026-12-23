import unittest

import numpy as np
from PIL import Image

from tools.edubot_assets import connected_components, remove_edge_gray_fringe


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


class GrayFringeCleanupTests(unittest.TestCase):
    def test_removes_border_connected_gray_but_preserves_colored_art(self):
        # Gray fringe reaches the crop's outer edge, as it would in a padded crop.
        rgba = np.zeros((9, 9, 4), dtype=np.uint8)
        rgba[:, :] = (150, 150, 150, 255)
        rgba[3:6, 3:6] = (40, 150, 230, 255)

        cleaned, removed = remove_edge_gray_fringe(Image.fromarray(rgba))

        result = np.asarray(cleaned)
        self.assertGreater(removed, 0)
        self.assertEqual(result[0, 0, 3], 0)
        self.assertEqual(result[4, 4, 3], 255)

    def test_removes_gray_halo_separated_from_crop_border_by_transparency(self):
        # Real component crops have transparent padding around the artwork.
        rgba = np.zeros((13, 13, 4), dtype=np.uint8)
        rgba[3:10, 3:10] = (175, 175, 175, 255)  # external gray halo
        rgba[5:8, 5:8] = (35, 145, 225, 255)     # enclosed colored artwork

        cleaned, removed = remove_edge_gray_fringe(Image.fromarray(rgba))

        result = np.asarray(cleaned)
        self.assertGreater(removed, 0)
        self.assertEqual(result[3, 3, 3], 0)
        self.assertEqual(result[6, 6, 3], 255)

    def test_preserves_enclosed_neutral_white_detail(self):
        rgba = np.zeros((9, 9, 4), dtype=np.uint8)
        rgba[:, :] = (150, 150, 150, 255)
        rgba[2:7, 2:7] = (40, 150, 230, 255)
        rgba[4, 4] = (245, 245, 245, 255)

        cleaned, removed = remove_edge_gray_fringe(Image.fromarray(rgba))

        result = np.asarray(cleaned)
        self.assertGreater(removed, 0)
        self.assertEqual(result[4, 4, 3], 255)


if __name__ == "__main__":
    unittest.main()
