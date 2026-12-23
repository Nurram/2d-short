import unittest
from pathlib import Path

from tools.edubot_rig import DEFAULT_RIG, validate_rig


class EduBotRigTests(unittest.TestCase):
    def test_committed_rig_references_existing_assets(self):
        self.assertTrue(DEFAULT_RIG.is_file(), "rig.json must exist")
        self.assertEqual(validate_rig(DEFAULT_RIG), [])


if __name__ == "__main__":
    unittest.main()
