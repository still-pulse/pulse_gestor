from unittest import TestCase

from pulse_gestor.indicadores.doctype.gestor_unit_triage_protocol_period.gestor_unit_triage_protocol_period import (
	periods_overlap,
)


class TestGestorUnitTriageProtocolPeriod(TestCase):
	def test_periodos_adjacentes_nao_se_sobrepoem(self):
		self.assertFalse(periods_overlap("2026-01-01", "2026-06-30", "2026-07-01", None))

	def test_data_final_e_inclusiva(self):
		self.assertTrue(periods_overlap("2026-01-01", "2026-06-30", "2026-06-30", None))

	def test_periodo_sem_fim_impede_nova_vigencia(self):
		self.assertTrue(periods_overlap("2026-01-01", None, "2027-01-01", "2027-12-31"))

	def test_periodos_passados_nao_se_sobrepoem(self):
		self.assertFalse(periods_overlap("2027-01-01", None, "2026-01-01", "2026-12-31"))
