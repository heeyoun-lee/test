"""catalog 테스트의 ID와 매핑(notes/FEATURE_MAP.md)이 맞는지 본다."""

from django.test import SimpleTestCase

from catalog.tests.ids import check


class CatalogIdTest(SimpleTestCase):
    def test_ids_match_feature_map(self):
        errors = check("catalog")
        self.assertEqual(errors, [], "\n" + "\n".join(errors))
