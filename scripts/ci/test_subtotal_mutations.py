"""Mutation-test the dbt order subtotal assertion against a small order ledger."""

import re
import sqlite3
import unittest
from pathlib import Path


ASSERTION = Path(__file__).resolve().parents[2] / "dbt/tests/assert_order_subtotal_reconciles.sql"
MUTATIONS = (
    ("lose orders without details", "left join", "inner join"),
    ("ignore missing totals", "t.sales_order_id is null or ", ""),
    ("use only the largest line", "sum(line_total)", "max(line_total)"),
    (
        "ignore understated headers",
        "abs(h.subtotal - t.net_revenue)",
        "(h.subtotal - t.net_revenue)",
    ),
    ("reject a one-cent difference", "> 0.01", ">= 0.01"),
    ("allow a two-cent difference", "> 0.01", "> 0.02"),
)


class SubtotalMutationTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript(
            """
            create table brnz_sales_orders (sales_order_id integer, subtotal numeric);
            create table slvr_sales_orders (sales_order_id integer, line_total numeric);
            insert into brnz_sales_orders values
                (1, 12), (2, 0), (3, 0.02), (4, 0), (5, 0.01), (6, 0);
            insert into slvr_sales_orders values
                (1, 5), (1, 7), (3, 0), (4, 0.02), (5, 0), (6, 0.01);
            """
        )
        # Only resolve relation names. Execute the predicates from the checked-in SQL.
        self.query = re.sub(r"{{\s*ref\('([a-z_]+)'\)\s*}}", r"\1", ASSERTION.read_text())

    def violations(self, query):
        return sorted(row[0] for row in self.db.execute(query))

    def test_subtotal_mutations(self):
        # Order 2 lacks lines. Orders 3 and 4 differ by two cents in opposite directions.
        expected = [2, 3, 4]
        self.assertEqual(self.violations(self.query), expected, "baseline assertion failed")
        for name, original, replacement in MUTATIONS:
            with self.subTest(mutation=name):
                self.assertEqual(self.query.count(original), 1, "update mutation for current SQL")
                mutant = self.query.replace(original, replacement)
                self.assertNotEqual(self.violations(mutant), expected, "mutant survived")


if __name__ == "__main__":
    unittest.main(verbosity=2)
