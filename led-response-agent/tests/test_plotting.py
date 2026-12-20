import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import plotting as p

class PlotSelectionTests(unittest.TestCase):
    def test_origin_export_text_lines_removed_without_axis_change(self):
        from lxml import etree
        with tempfile.TemporaryDirectory() as folder:
            svg = Path(folder) / 'one.svg'
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><text x="1" y="2">A</text><path d="M1,3 L10,3" style="stroke: black; stroke-width: 5;"/><path d="M0,20 L100,20" style="stroke: black; stroke-width: 2;"/></svg>', encoding='utf-8')
            self.assertEqual(p.remove_origin_text_lines(svg), 1)
            tree = etree.parse(str(svg))
            paths = tree.xpath('//*[local-name()="path"]')
            self.assertEqual(len(paths), 1)
            self.assertEqual(paths[0].get('d'), 'M0,20 L100,20')

    def test_installed_origin_has_priority(self):
        for choice in ['ask','python','install']:
            self.assertEqual(p.choose_backend({'executable':'Origin64.exe'},choice),'origin')

    def test_explicit_python_without_origin(self):
        self.assertEqual(p.choose_backend(None,'python',interactive=False),'python')

    def test_interactive_install_choice(self):
        self.assertEqual(p.choose_backend(None,prompt=lambda _: '1',interactive=True),'install')

    def test_interactive_python_choice(self):
        self.assertEqual(p.choose_backend(None,prompt=lambda _: '2',interactive=True),'python')

    def test_noninteractive_requires_choice(self):
        with self.assertRaises(p.SelectionRequired):p.choose_backend(None,interactive=False)

    def test_invalid_choice_stops(self):
        with self.assertRaises(p.SelectionRequired):p.choose_backend(None,prompt=lambda _: '',interactive=True)

    def test_eof_stops_without_fallback(self):
        def eof(_):raise EOFError
        with self.assertRaises(p.SelectionRequired):p.choose_backend(None,prompt=eof,interactive=True)

    @patch.object(p,'render_python')
    @patch.object(p.webbrowser,'open')
    @patch.object(p,'detect_origin',return_value=None)
    def test_install_opens_official_page_without_rendering(self,detect,open_page,render):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(p.SelectionRequired):p.make_plots({},Path(folder),'install')
        open_page.assert_called_once_with(p.DOWNLOAD)
        render.assert_not_called()

    @patch.object(p,'render_python')
    @patch.object(p,'render_origin',side_effect=RuntimeError('automation unavailable'))
    @patch.object(p,'detect_origin',return_value={'executable':'Origin64.exe'})
    def test_origin_failure_does_not_fall_back(self,detect,origin,python):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(RuntimeError):p.make_plots({'dc_valid':[],'frequency':[]},Path(folder),'python')
        python.assert_not_called()

if __name__=='__main__':unittest.main()
