import unittest

from streamlit.testing.v1 import AppTest


class StreamlitAppStateTests(unittest.TestCase):
    def test_initial_route_inputs_are_empty(self):
        app = AppTest.from_file("app.py")
        app.run(timeout=10)

        self.assertEqual(len(app.exception), 0)
        self.assertIsNone(app.selectbox[0].value)
        self.assertIsNone(app.selectbox[1].value)
        self.assertEqual(app.selectbox[2].value, "步行")
        self.assertNotIn("添加途径点", [button.label for button in app.button])
        self.assertNotIn("暂未添加途径点", [caption.value for caption in app.caption])

    def test_amap_component_height_has_room_for_result_sections(self):
        with open("app.py", encoding="utf-8") as source_file:
            source = source_file.read()

        self.assertIn("height=1500", source)


if __name__ == "__main__":
    unittest.main()
