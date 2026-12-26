import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))
from app.services import quotations
from app.services.catalog import Catalog
from app.services.quotations import QuotationService
from app.core.template import DEFAULT_TEMPLATE
from tests.fixtures.generate_sample_pdf import generate_quotation_pdf
from tests.fixtures.sample_products import get_sample_products
from tests.test_pipeline import MockImageDownloader


class SessionEvictionTests(unittest.TestCase):
    def setUp(self):
        products = get_sample_products()
        for i, product in enumerate(products, 1):
            product.id = i
        self.service = QuotationService(Catalog(products), DEFAULT_TEMPLATE, MockImageDownloader(), max_sessions=2)
        self.pdf = generate_quotation_pdf(num_pages=1)
        self.now = 1_000_000.0

    def create(self, owner):
        with patch.object(quotations.time, 'time', return_value=self.now):
            return self.service.create(owner, 'quote.pdf', self.pdf)

    def get(self, quotation):
        with patch.object(quotations.time, 'time', return_value=self.now):
            return self.service.get(quotation.id, quotation.owner)

    def test_full_workspace_drops_least_recently_used_session(self):
        first = self.create('a')
        self.now += 10
        second = self.create('b')
        self.now += 10
        self.get(first)  # first is still being edited
        self.now += 10

        third = self.create('c')

        self.assertEqual(set(self.service.quotations), {first.id, third.id})
        with self.assertRaises(KeyError):
            self.get(second)

    def test_idle_sessions_expire(self):
        idle = self.create('a')
        self.now += quotations.SESSION_IDLE_SECONDS + 1

        fresh = self.create('b')

        self.assertEqual(set(self.service.quotations), {fresh.id})
        with self.assertRaises(KeyError):
            self.get(idle)


if __name__ == '__main__':
    unittest.main()
