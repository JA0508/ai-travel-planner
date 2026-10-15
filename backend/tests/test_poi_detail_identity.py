from __future__ import annotations

import unittest
from copy import deepcopy

from pydantic import ValidationError

from app.schemas import POIDetailPreviewRequest
from app.services.poi_detail_identity import select_poi_detail_candidate


class POIDetailIdentityTests(unittest.TestCase):
    def test_id_allows_provider_name_change_without_mutating_candidates(self) -> None:
        candidates = [{"provider_place_id": "garden", "name": "上海豫园"}]
        before = deepcopy(candidates)
        result = select_poi_detail_candidate(candidates, name="豫园", canonical_place_id="garden")
        self.assertEqual(result, before[0])
        self.assertEqual(candidates, before)

    def test_missing_or_duplicate_provider_id_cannot_verify_known_identity(self) -> None:
        for candidates in [[], [{"name": "豫园"}], [
            {"name": "豫园", "provider_place_id": "garden"},
            {"name": "豫园", "provider_place_id": "garden"},
        ]]:
            with self.subTest(candidates=candidates):
                self.assertIsNone(select_poi_detail_candidate(
                    candidates, name="豫园", canonical_place_id="garden",
                ))

    def test_missing_and_nonstring_names_are_not_matches(self) -> None:
        for candidate in [{}, {"name": None}, {"name": []}]:
            with self.subTest(candidate=candidate):
                self.assertIsNone(select_poi_detail_candidate(
                    [candidate], name="豫园", canonical_place_id=None,
                ))

    def test_only_surrounding_whitespace_is_ignored_for_name_matching(self) -> None:
        self.assertEqual(select_poi_detail_candidate(
            [{"name": " 豫园 "}], name="豫园", canonical_place_id=None,
        ), {"name": " 豫园 "})
        self.assertIsNone(select_poi_detail_candidate(
            [{"name": "豫 园"}], name="豫园", canonical_place_id=None,
        ))

    def test_request_retains_optional_identity_and_rejects_empty_identity(self) -> None:
        self.assertIsNone(POIDetailPreviewRequest(name="豫园").canonical_place_id)
        self.assertEqual(POIDetailPreviewRequest.model_validate({
            "name": "豫园", "canonical_place_id": "garden",
        }).model_dump()["canonical_place_id"], "garden")
        with self.assertRaises(ValidationError):
            POIDetailPreviewRequest(name="豫园", canonical_place_id="")
