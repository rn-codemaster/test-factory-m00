# Rails exit test (B4): this test is supposed to fail so GitHub branch protection
# can be shown to block a failing pull request from merging into main.
# Do not merge this branch. Close the throwaway PR unmerged.

def test_b4_throwaway_deliberately_fails():
    assert False
