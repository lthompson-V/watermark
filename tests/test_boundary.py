import ast


def _names_used(path):
    tree = ast.parse(open(path).read(), path)
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            names.add(node.module)
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.Attribute):
            names.add(node.attr)
        elif isinstance(node, ast.Name):
            names.add(node.id)
    return names


FORBIDDEN = {"wm.detector", "detector", "word_color", "colorer", "Colorer", "hidden", "key",
            "advance", "set_sim_time", "reset_state", "add_account", "set_config"}


def test_oracle_has_no_key_or_clock_access():
    used = _names_used("attacks/oracle.py")
    assert not (used & FORBIDDEN), used & FORBIDDEN


def test_query_access_attacks_have_no_key_or_clock_access():
    for f in ("attacks/removal_query.py", "attacks/forgery_query.py"):
        used = _names_used(f)
        assert not (used & FORBIDDEN), (f, used & FORBIDDEN)