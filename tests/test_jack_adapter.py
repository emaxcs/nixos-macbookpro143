import importlib.util
import pathlib
import unittest

spec = importlib.util.spec_from_file_location(
    "jack_adapter", pathlib.Path(__file__).parents[1] / "scripts/adapt-cs8409-jack.py"
)
adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)


class JackAdapterTest(unittest.TestCase):
    def setUp(self):
        self.text = (
            "codec->jacktbl.list\ni < codec->jacktbl.used; i++, jack++\n"
            "jack = snd_array_new(&codec->jacktbl);\n"
            "jack->jack_dirty = 1;\n        if (existing_nid_jack) {\n"
            "jack->tag = codec->jacktbl.used;\n"
            "codec->jacktbl.list\ni < codec->jacktbl.used; i++, jack++\n"
        )

    def test_list_lifetime_and_traversal(self):
        result = adapter.adapt(self.text)
        self.assertIn("kzalloc(sizeof(*jack), GFP_KERNEL)", result)
        self.assertIn("codec->jacktbl_last->next = jack", result)
        self.assertIn("codec->jacktbl_used++", result)
        self.assertEqual(result.count("jack = jack->next"), 2)
        self.assertNotIn("codec->jacktbl.", result)

    def test_unknown_context_fails(self):
        with self.assertRaises(ValueError):
            adapter.adapt(self.text.replace("snd_array_new", "other"))
