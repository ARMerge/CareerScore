"""Tests for reference catalog and health endpoints."""

from rest_framework.test import APITestCase


class ReferencesAndHealthAPITestCase(APITestCase):
    def test_health_endpoint(self):
        resp = self.client.get("/api/v1/health/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["status"], "ok")
        self.assertIn("jsearchConfigurado", resp.data)

    def test_areas_catalog(self):
        resp = self.client.get("/api/v1/referencias/areas/")
        self.assertEqual(resp.status_code, 200)
        ids = {area["id"] for area in resp.data["areas"]}
        self.assertIn("tecnologia", ids)
        self.assertIn("fisioterapia", ids)

    def test_competencias_catalog_filtered(self):
        resp = self.client.get("/api/v1/referencias/competencias/?area=Tecnologia%20e%20Dados&areaId=tecnologia")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("React", resp.data["porArea"]["Tecnologia e Dados"])
        self.assertTrue(len(resp.data["vagas"]) > 0)

    def test_plataformas_area_specific(self):
        resp = self.client.get("/api/v1/referencias/plataformas/?areaId=tecnologia")
        self.assertEqual(resp.status_code, 200)
        nomes = [p["nome"] for p in resp.data["plataformas"]]
        self.assertIn("Programathor", nomes)
        self.assertIn("LinkedIn Jobs", nomes)

    def test_recursos_estudo_and_fallback(self):
        resp = self.client.get("/api/v1/referencias/recursos-estudo/?competencias=React,TopicoNovo")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data["recursos"]), 2)
        self.assertEqual(resp.data["recursos"][0]["url"], "https://react.dev/learn")
        self.assertIn("roadmap.sh/search", resp.data["recursos"][1]["url"])

    def test_faixas_and_weights(self):
        resp = self.client.get("/api/v1/referencias/faixas-compatibilidade/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data["faixas"]), 4)
        self.assertEqual(resp.data["pesos"]["area"], 20)

    def test_openapi_schema_endpoint(self):
        resp = self.client.get("/api/schema/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("paths", resp.data)
        self.assertIn("/api/v1/analises/", resp.data["paths"])
