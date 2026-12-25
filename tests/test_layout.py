from src.redaffair import layout as L


def test_rect_precedence():
    L.LAYOUT.clear()
    L.BAKED.clear()
    try:
        r = L.get_rect('menu', 'content', {'x': 0.1, 'y': 0.1, 'w': 0.8, 'h': 0.8, 's': 1})
        assert r['x'] == 0.1 and r['w'] == 0.8
        L.BAKED['menu'] = {'content': {'x': 0.2, 'y': 0.2, 'w': 0.6, 'h': 0.6, 's': 0.9}}
        r = L.get_rect('menu', 'content', {'x': 0.1, 'y': 0.1, 'w': 0.8, 'h': 0.8, 's': 1})
        assert r['x'] == 0.2 and r['s'] == 0.9
        L.LAYOUT['menu'] = {'content': {'x': 0.3, 'y': 0.3, 'w': 0.5, 'h': 0.5, 's': 1.1}}
        r = L.get_rect('menu', 'content', {})
        assert r['x'] == 0.3 and r['s'] == 1.1
    finally:
        L.LAYOUT.clear()
        L.BAKED.clear()


def test_parse_export_roundtrip():
    text = '\n'.join([
        'RACF LAYOUT 1 1080x2400',
        'workshop | rail | x=0.0000 y=0.0000 w=0.2300 h=1.0000 s=1.000',
        'workshop.cast | section | x=0.2300 y=0.0000 w=0.7700 h=0.9800 s=0.850',
        'menu | content | x=0.0500 y=0.0500 w=0.9000 h=0.9000 s=0.900',
    ])
    parsed = L.parse_export(text)
    assert parsed['workshop']['rail']['w'] == 0.23
    assert parsed['workshop.cast']['section']['s'] == 0.85
    assert parsed['menu']['content']['x'] == 0.05


def test_reset_page():
    L.LAYOUT.clear()
    L.LAYOUT['menu'] = {'content': {'x': 0.1, 'y': 0.1, 'w': 0.5, 'h': 0.5, 's': 1}}
    L.reset_page('menu')
    assert 'menu' not in L.LAYOUT
