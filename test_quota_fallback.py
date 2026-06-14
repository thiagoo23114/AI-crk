import json
import unittest
from unittest import mock
import urllib.error

import memory_manager


class QuotaFallbackTests(unittest.TestCase):
    def setUp(self):
        memory_manager.API_KEY = "fake-key"
        memory_manager.API_KEYS = ["fake-key"]
        memory_manager.QUOTA_EXHAUSTED = False
        memory_manager.QUOTA_EXHAUSTED_UNTIL = 0

    def test_tries_next_model_when_first_model_is_unavailable(self):
        calls = []

        def fake_urlopen(req, context=None, timeout=None):
            calls.append(req.full_url)
            if "gemini-3.5-flash" in req.full_url:
                raise urllib.error.HTTPError(
                    url=req.full_url,
                    code=404,
                    msg="Not Found",
                    hdrs={},
                    fp=None,
                )

            class SuccessResponse:
                def __enter__(self):
                    return self

                def __exit__(self, exc_type, exc, tb):
                    return False

                def read(self):
                    return b'{"candidates":[{"content":{"parts":[{"text":"respuesta de fallback"}]}}]}'

            return SuccessResponse()

        with mock.patch("memory_manager.urllib.request.urlopen", side_effect=fake_urlopen):
            result = memory_manager.get_gemini_response(
                "system",
                [{"role": "user", "parts": [{"text": "hola"}]}],
            )

        self.assertEqual(result, "respuesta de fallback")
        self.assertTrue(any("gemini-3.5-flash" in url for url in calls))
        self.assertTrue(any("gemini-2.0-flash" in url for url in calls))

    def test_tries_next_model_when_first_model_is_quota_exhausted(self):
        calls = []

        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

            def read(self):
                return b'{}'

        def fake_urlopen(req, context=None, timeout=None):
            calls.append(req.full_url)
            if "gemini-3.5-flash" in req.full_url:
                raise urllib.error.HTTPError(
                    url=req.full_url,
                    code=429,
                    msg="Too Many Requests",
                    hdrs={},
                    fp=None,
                )

            class SuccessResponse:
                def __enter__(self):
                    return self

                def __exit__(self, exc_type, exc, tb):
                    return False

                def read(self):
                    return b'{"candidates":[{"content":{"parts":[{"text":"respuesta de respaldo"}]}}]}'

            return SuccessResponse()

        with mock.patch("memory_manager.urllib.request.urlopen", side_effect=fake_urlopen):
            result = memory_manager.get_gemini_response(
                "system",
                [{"role": "user", "parts": [{"text": "hola"}]}],
            )

        self.assertEqual(result, "respuesta de respaldo")
        self.assertTrue(any("gemini-3.5-flash" in url for url in calls))
        self.assertTrue(any("gemini-2.0-flash" in url for url in calls))

    def test_429_sets_quota_guard_and_avoids_repeated_calls(self):
        calls = {"count": 0}

        def fake_urlopen(req, context=None, timeout=None):
            calls["count"] += 1
            raise urllib.error.HTTPError(
                url="https://example.test",
                code=429,
                msg="Too Many Requests",
                hdrs={},
                fp=None,
            )

        with mock.patch("memory_manager.urllib.request.urlopen", side_effect=fake_urlopen):
            first = memory_manager.get_gemini_response(
                "system",
                [{"role": "user", "parts": [{"text": "hola"}]}],
            )
            second = memory_manager.get_gemini_response(
                "system",
                [{"role": "user", "parts": [{"text": "otra vez"}]}],
            )

        self.assertIn("límite de cuota", first.lower())
        self.assertTrue(memory_manager.QUOTA_EXHAUSTED)
        self.assertGreaterEqual(calls["count"], 3)
        self.assertIn("límite de cuota", second.lower())


    def test_shadow_ship_characters_include_affection_and_illusion(self):
        with open("characters.json", "r", encoding="utf-8") as handle:
            characters = json.load(handle)

        expected_ids = {
            "shadow_vainilla",
            "shadow_flour",
            "shadow_salt",
            "shadow_chesse",
            "shadow_cacao",
            "shadow_spice",
            "shadow_sugar",
            "shadow_berry",
            "shadow_wilily",
        }

        found_ids = {item["id"] for item in characters if item["id"].startswith("shadow_")}

        self.assertTrue(expected_ids.issubset(found_ids), f"Faltan personajes Shadow: {expected_ids - found_ids}")

        for item in characters:
            if item["id"] in expected_ids:
                text = " ".join(
                    [item.get("name", ""), item.get("description", ""), item.get("bio", ""), item.get("personality_prompt", "")]
                ).lower()
                self.assertTrue(
                    any(term in text for term in ("amor", "ternura", "ilusión", "ilusion", "afecto", "dulzura")),
                    f"El personaje {item['id']} no está expresando una voz tierna o de ilusión.",
                )

    def test_tries_next_api_key_when_first_key_fails(self):
        calls = []

        def fake_urlopen(req, context=None, timeout=None):
            calls.append(req.full_url)
            if "key=fake-key" in req.full_url:
                raise urllib.error.HTTPError(
                    url=req.full_url,
                    code=429,
                    msg="Too Many Requests",
                    hdrs={},
                    fp=None,
                )

            class SuccessResponse:
                def __enter__(self):
                    return self

                def __exit__(self, exc_type, exc, tb):
                    return False

                def read(self):
                    return b'{"candidates":[{"content":{"parts":[{"text":"respuesta con segunda key"}]}}]}'

            return SuccessResponse()

        memory_manager.API_KEYS = ["fake-key", "second-key"]

        with mock.patch("memory_manager.urllib.request.urlopen", side_effect=fake_urlopen):
            result = memory_manager.get_gemini_response(
                "system",
                [{"role": "user", "parts": [{"text": "hola"}]}],
            )

        self.assertEqual(result, "respuesta con segunda key")
        self.assertTrue(any("key=fake-key" in url for url in calls))
        self.assertTrue(any("key=second-key" in url for url in calls))


if __name__ == "__main__":
    unittest.main()
