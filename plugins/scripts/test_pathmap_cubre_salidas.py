"""STD-RUN-001 §6: todo documento que produce una skill especializada tiene su ubicación definida en el pathmap.

KNOWN_GAPS son las brechas conocidas al 2026-11-28; solo pueden disminuir: una brecha nueva falla, y una brecha corregida
debe retirarse de la lista (así no se reintroduce).
"""
import pathlib, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_pathmap

KNOWN_GAPS = {
    'architecture-design': ['ACP', 'ADH', 'CFR', 'GOV'],
    'bi-analytics': ['SIN_PATHMAP'],
    'courses': ['SIN_PATHMAP'],
    'infra-architecture-design': ['IAC', 'IAR', 'IBL', 'ICM', 'ICP', 'IDP', 'IDS', 'IFO', 'IGR', 'IHO', 'IIA', 'IOB', 'IRB', 'IRL', 'IRQ', 'ISA', 'ISD', 'ITA', 'ITP', 'IXL', 'IXP'],
    'kb-quality-consistency-assurance': ['QAR'],
    'mobile-development': ['SIN_PATHMAP'],
    'web-development': ['SIN_PATHMAP'],
}


class PathmapCoverage(unittest.TestCase):
    def test_no_hay_brechas_nuevas_ni_olvidadas(self):
        now = check_pathmap.gaps()
        new = {k: v for k, v in now.items() if v != KNOWN_GAPS.get(k)}
        fixed = {k: v for k, v in KNOWN_GAPS.items() if k not in now or now[k] != v}
        self.assertFalse(new, 'brechas nuevas o cambiadas (defina la ubicación en el pathmap): %s' % new)
        self.assertFalse(fixed, 'brechas ya corregidas: retírelas de KNOWN_GAPS: %s' % fixed)


if __name__ == '__main__':
    unittest.main()
