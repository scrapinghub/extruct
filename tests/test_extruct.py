# mypy: disallow_untyped_defs=False
import json
import unittest

import pytest

import extruct
from extruct.utils import parse_html
from tests import get_testdata, jsonize_dict, replace_node_ref_with_node_id


@pytest.mark.parametrize("uniform", [False, True])
@pytest.mark.parametrize("errors", ["ignore", "log"])
def test_failed_syntax_preserves_successful_extraction(uniform, errors, caplog):
    body = (
        '<html><head><meta property="og:title" content="Example">'
        '<link rel="schema.DC"></head></html>'
    )
    data = extruct.extract(
        body, syntaxes=["opengraph", "dublincore"], uniform=uniform, errors=errors
    )
    if uniform:
        assert data == {
            "opengraph": [
                {"og:title": "Example", "@context": {"og": "http://ogp.me/ns#"}}
            ]
        }
    else:
        assert data == {
            "opengraph": [
                {
                    "namespace": {"og": "http://ogp.me/ns#"},
                    "properties": [("og:title", "Example")],
                }
            ]
        }
    if errors == "log":
        assert len(caplog.records) == 1
        assert "Failed to extract dublincore" in caplog.records[0].message
        assert caplog.records[0].exc_info[1].args == ("href",)
    else:
        assert not caplog.records


@pytest.mark.parametrize("uniform", [False, True])
def test_failed_syntax_strict_raises_original_error(uniform):
    body = (
        '<html><head><meta property="og:title" content="Example">'
        '<link rel="schema.DC"></head></html>'
    )
    with pytest.raises(KeyError) as exc_info:
        extruct.extract(body, syntaxes=["opengraph", "dublincore"], uniform=uniform)
    assert exc_info.value.args == ("href",)


class TestGeneric(unittest.TestCase):

    maxDiff = None

    def test_all(self):
        body = get_testdata("songkick", "elysianfields.html")
        expected = json.loads(
            get_testdata("songkick", "elysianfields.json").decode("UTF-8")
        )
        data = extruct.extract(
            body, base_url="http://www.songkick.com/artists/236156-elysian-fields"
        )

        self.assertEqual(jsonize_dict(data), expected)

    def test_rdfa_is_preserving_order(self):
        # See https://github.com/scrapinghub/extruct/issues/116
        body = get_testdata("songkick", "elysianfields_1.html")
        expected = json.loads(
            get_testdata("songkick", "elysianfields_1.json").decode("UTF-8")
        )
        data = extruct.extract(
            body, base_url="http://www.songkick.com/artists/236156-elysian-fields"
        )
        self.assertEqual(jsonize_dict(data)["rdfa"], expected["rdfa"])

    def test_microdata_custom_url(self):
        body, expected = self._microdata_custom_url("product_custom_url.json")
        tree = parse_html(body, encoding="UTF-8")
        data = extruct.extract(
            tree, base_url="http://some-example.com", syntaxes=["microdata"]
        )
        self.assertEqual(data, expected)

    def test_microdata_with_returning_node(self):
        body, expected = self._microdata_custom_url(
            "product_custom_url_and_node_id.json"
        )
        data = extruct.extract(
            body,
            base_url="http://some-example.com",
            syntaxes=["microdata"],
            return_html_node=True,
        )
        replace_node_ref_with_node_id(data)
        self.assertEqual(data, expected)

    def test_deprecated_url(self):
        body, expected = self._microdata_custom_url("product_custom_url.json")
        with pytest.warns(DeprecationWarning):
            data = extruct.extract(
                body, url="http://some-example.com", syntaxes=["microdata"]
            )
        self.assertEqual(data, expected)

    def test_extra_kwargs(self):
        body, _ = self._microdata_custom_url("product_custom_url.json")
        with self.assertRaises(TypeError):
            extruct.extract(body, foo="bar")  # type: ignore[call-arg]

    def _microdata_custom_url(self, test_file):
        body = get_testdata("schema.org", "product.html")
        expected = {
            "microdata": json.loads(
                get_testdata("schema.org", test_file).decode("UTF-8")
            )
        }
        return body, expected

    def test_errors(self):
        body = ""

        # raise exceptions
        with self.assertRaises(Exception):
            data = extruct.extract(body)

        # ignore exceptions
        data = extruct.extract(body, errors="ignore")
        assert data == {}

        # ignore exceptions
        data = extruct.extract(body, errors="log")
        assert data == {}
