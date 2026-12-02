"""Source-level UI regression checks; no graphical display required."""
import ast
import unittest
from pathlib import Path


class WindowChromeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(__file__).resolve().parents[1] / 'nuxelamp' / 'app.py'
        cls.tree = ast.parse(source.read_text(encoding="utf-8"))
        amp = next(node for node in cls.tree.body if isinstance(node, ast.ClassDef) and node.name == 'Amp')
        cls.build = next(node for node in amp.body if isinstance(node, ast.FunctionDef) and node.name == 'build')
        cls.options = next(node for node in amp.body if isinstance(node, ast.FunctionDef) and node.name == 'options')

    def test_main_window_undecorated(self):
        calls = [node for node in ast.walk(self.build) if isinstance(node, ast.Call)]
        decorations = [call for call in calls if ast.unparse(call.func) == 'self.win.set_decorated']
        self.assertEqual(len(decorations), 1)
        self.assertEqual(ast.unparse(decorations[0].args[0]), "not LINUX")

    def test_no_redundant_player_header(self):
        calls = [node for node in ast.walk(self.build) if isinstance(node, ast.Call)]
        panel_names = [ast.literal_eval(call.args[0]) for call in calls if ast.unparse(call.func) == 'self.panel']
        self.assertNotIn('Nuxel Amp', panel_names)
        self.assertIn('Equalizer', panel_names)
        self.assertIn('Playlist', panel_names)
        self.assertNotIn('Hide player', ast.unparse(self.build))
        self.assertIn('Quit Nuxel Amp', ast.unparse(self.options))
