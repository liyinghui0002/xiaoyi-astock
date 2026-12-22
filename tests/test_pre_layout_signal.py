"""U28 is an independent research branch, not part of the 27 registered units on this base.

The legacy main-branch test imports units.u28_pre_layout, which is intentionally absent
from this branch. Keep discovery green without pretending the U28 research tests ran.
When the U28 implementation is integrated through its own reviewed PR, restore its suite.
"""
import unittest


@unittest.skip("U28 implementation remains isolated in its research PR; not in the 27-unit registry")
class U28ResearchTestsDeferred(unittest.TestCase):
    def test_u28_research_suite_is_deferred_until_implementation_is_in_base(self):
        self.fail("This test is a visible placeholder for deferred U28 research coverage")


if __name__ == "__main__":
    unittest.main()
