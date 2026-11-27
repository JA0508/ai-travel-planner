from __future__ import annotations

import unittest
from dataclasses import replace

from app.services.place_identity_resolution import (
    PlaceIdentityResolutionError,
    confirm_place_identity,
    discover_place_identities,
    search_place_identity_suggestions,
)
from app.services.poi_discovery_provider import PoiDiscoveryCandidate, PoiDiscoveryCapability, PoiDiscoveryUnavailable


class StaticPoiProvider:
    def capability(self) -> PoiDiscoveryCapability:
        return PoiDiscoveryCapability(
            provider="amap", app_env="test", mode="required", required=True,
            poi_discovery_enabled=True, text_search_enabled=True, around_search_enabled=True,
            catalog_fallback_enabled=False, missing_config=(), production_ready=True,
        )

    def search_text(self, *, keyword: str, city: str, offset: int) -> list[PoiDiscoveryCandidate]:
        return [
            PoiDiscoveryCandidate(
                name="西湖风景名胜区", address="杭州市西湖区", type="风景名胜", typecode="110000",
                business_area="杭州", latitude=30.235, longitude=120.148, provider_place_id="amap-west-lake",
            ),
            PoiDiscoveryCandidate(
                name="西湖音乐喷泉", address="杭州市上城区", type="风景名胜", typecode="110000",
                business_area="杭州", latitude=30.251, longitude=120.164, provider_place_id="amap-fountain",
            ),
        ][:offset]

    def search_around(self, **_: object) -> list[PoiDiscoveryCandidate]:
        return []


class PlaceIdentityResolutionTests(unittest.TestCase):
    def test_day_prefixed_visit_excludes_daily_start_preference(self):
        identities = discover_place_identities(
            direct_user_text="重庆三天，两位朋友。Day1 20:30到江北机场，住解放碑附近。Day3 16:30离开且14:30前到机场。第二天想去洪崖洞，每天10点开始。",
            city="重庆", provider=StaticPoiProvider(),
        )
        self.assertEqual([item.original_name for item in identities], ["洪崖洞"])

    def test_legacy_place_limit_recovery_does_not_search_planning_instructions(self):
        expected = ["兵马俑", "陕西历史博物馆", "大雁塔", "西安城墙", "大唐芙蓉园", "钟楼", "鼓楼", "碑林博物馆", "小雁塔"]
        identities = discover_place_identities(
            direct_user_text="西安两天，想去" + "、".join(expected) + "。不要擅自删除必去地点，也不要牺牲返程缓冲。",
            city="西安", provider=StaticPoiProvider(),
        )
        self.assertEqual([item.original_name for item in identities], expected)

    def test_xian_planning_instructions_are_not_place_queries(self):
        queries = []

        class RecordingProvider(StaticPoiProvider):
            def search_text(self, *, keyword, city, offset):
                queries.append(keyword)
                return super().search_text(keyword=keyword, city=city, offset=offset)

        identities = discover_place_identities(
            direct_user_text=(
                "西安两天，第一天12:00到西安北站，第二天15:00从西安北站离开，14:00前到站。"
                "一定想去兵马俑、陕西历史博物馆、大雁塔、西安城墙。每天10点开始，"
                "下午需要休息1小时，单段步行尽量25分钟以内。若安排不下，请说明冲突并让我选择，"
                "不要擅自删除必去地点，也不要牺牲返程缓冲。"
            ), city="西安", provider=RecordingProvider(),
        )
        expected = ["兵马俑", "陕西历史博物馆", "大雁塔", "西安城墙"]
        self.assertEqual([item.original_name for item in identities], expected)
        self.assertEqual(queries, expected)
        self.assertTrue(all(item.resolution_status == "ambiguous" for item in identities))

    def test_rest_preference_is_not_sent_to_provider_as_a_place(self):
        queries = []
        class RecordingProvider(StaticPoiProvider):
            def search_text(self, *, keyword, city, offset):
                queries.append(keyword)
                return super().search_text(keyword=keyword, city=city, offset=offset)
        identities = discover_place_identities(
            direct_user_text="两人杭州两天，想去西湖、龙井村，午饭和下午需要坐下休息。",
            city="杭州", provider=RecordingProvider(),
        )
        self.assertEqual([item.original_name for item in identities], ["西湖", "龙井村"])
        self.assertEqual(queries, ["西湖", "龙井村"])

    def test_station_query_prefers_station_over_hotel_containing_station_name(self) -> None:
        class StationProvider(StaticPoiProvider):
            def search_text(self, **_: object) -> list[PoiDiscoveryCandidate]:
                base = super().search_text(keyword="", city="", offset=1)[0]
                return [
                    replace(base, name="贵云李子坝酒店(重庆李子坝轻轨站店)", type="住宿服务;宾馆酒店", provider_place_id="fixture-hotel"),
                    replace(base, name="李子坝(地铁站)", type="交通设施服务;地铁站", provider_place_id="fixture-station"),
                ]

        identity = discover_place_identities(direct_user_text="重庆三天，想去李子坝轻轨站。", city="重庆", provider=StationProvider())[0]
        self.assertEqual(identity.confirmation_options[0].provider_place_id, "fixture-station")
        self.assertEqual(identity.resolution_status, "ambiguous")
        suggestions = search_place_identity_suggestions(identity=identity, provider=StationProvider())
        self.assertEqual(suggestions.recommended_provider_place_id, "fixture-station")
        hotel = search_place_identity_suggestions(identity=identity, provider=StationProvider(), query="贵云李子坝酒店")
        self.assertEqual(hotel.recommended_provider_place_id, "fixture-hotel")

    def test_duplicate_provider_ids_do_not_crowd_out_other_choices(self) -> None:
        class DuplicateProvider(StaticPoiProvider):
            def search_text(self, **_: object) -> list[PoiDiscoveryCandidate]:
                base = super().search_text(keyword="西湖", city="杭州", offset=1)[0]
                return [base, base, base, base] + [
                    replace(base, provider_place_id=f"distinct-{index}")
                    for index in range(4)
                ]

        identity = discover_place_identities(
            direct_user_text="我想去杭州玩两天，已经想去西湖。",
            city="杭州", provider=DuplicateProvider(),
        )[0]
        expected = ["amap-west-lake", "distinct-0", "distinct-1", "distinct-2"]
        self.assertEqual([o.provider_place_id for o in identity.confirmation_options], expected)
        suggestions = search_place_identity_suggestions(identity=identity, provider=DuplicateProvider())
        self.assertEqual([o.provider_place_id for o in suggestions.options], expected)
        self.assertEqual(suggestions.recommended_provider_place_id, expected[0])
        self.assertEqual(identity.resolution_status, "ambiguous")

    def test_manual_exact_query_outweighs_original_place_name(self) -> None:
        class NearbyProvider(StaticPoiProvider):
            def search_text(self, **_: object) -> list[PoiDiscoveryCandidate]:
                base = super().search_text(keyword="西湖", city="杭州", offset=1)[0]
                return [
                    replace(base, name="西湖音乐喷泉", provider_place_id="old-fountain"),
                    replace(base, name="西湖", provider_place_id="new-lake"),
                ]

        identity = discover_place_identities(
            direct_user_text="我想去杭州玩两天，已经想去西湖音乐喷泉。",
            city="杭州", provider=NearbyProvider(),
        )[0]
        identity = identity.model_copy(update={"original_name": "西湖音乐喷泉"}, deep=True)
        self.assertEqual(identity.confirmation_options[0].provider_place_id, "old-fountain")
        suggestions = search_place_identity_suggestions(
            identity=identity, query="西湖", provider=NearbyProvider(),
        )
        self.assertEqual(suggestions.recommended_provider_place_id, "new-lake")
        self.assertEqual([o.provider_place_id for o in suggestions.options],
                         ["new-lake", "old-fountain"])
        self.assertEqual(identity.original_name, "西湖音乐喷泉")
        self.assertEqual(identity.resolution_status, "ambiguous")
        confirmed = confirm_place_identity(
            identity=identity, provider_place_id="new-lake", search_query=suggestions.query,
            provider=NearbyProvider(),
        )
        self.assertEqual(confirmed.canonical_name, "西湖")

    def test_only_incomplete_candidates_leave_identity_unresolved(self) -> None:
        class PartialProvider(StaticPoiProvider):
            def search_text(self, **_: object) -> list[PoiDiscoveryCandidate]:
                candidates = super().search_text(keyword="西湖", city="杭州", offset=1)
                return [replace(candidates[0], latitude=None)]

        identity = discover_place_identities(
            direct_user_text="我想去杭州玩两天，已经想去西湖。",
            city="杭州", provider=PartialProvider(),
        )[0]
        self.assertEqual(identity.resolution_status, "unresolved")
        self.assertEqual(identity.confirmation_options, [])
        suggestions = search_place_identity_suggestions(identity=identity, provider=PartialProvider())
        self.assertEqual(suggestions.options, [])
        self.assertIsNone(suggestions.recommended_provider_place_id)
        with self.assertRaisesRegex(PlaceIdentityResolutionError, "place_identity_selection_incomplete"):
            confirm_place_identity(identity=identity, provider_place_id="amap-west-lake",
                                   provider=PartialProvider())

    def test_zero_coordinates_are_not_treated_as_missing(self) -> None:
        class ZeroProvider(StaticPoiProvider):
            def search_text(self, **_: object) -> list[PoiDiscoveryCandidate]:
                candidates = super().search_text(keyword="西湖", city="杭州", offset=1)
                return [replace(candidates[0], latitude=0.0, longitude=0.0)]

        identity = discover_place_identities(
            direct_user_text="我想去杭州玩两天，已经想去西湖。",
            city="杭州", provider=ZeroProvider(),
        )[0]
        self.assertEqual(len(identity.confirmation_options), 1)

    def test_incomplete_coordinates_are_not_offered_or_recommended(self) -> None:
        complete = StaticPoiProvider().search_text(keyword="西湖", city="杭州", offset=1)[0]
        for latitude, longitude in [(None, 120.148), (30.235, None)]:
            with self.subTest(latitude=latitude, longitude=longitude):
                class PartialProvider(StaticPoiProvider):
                    def search_text(self, **_: object) -> list[PoiDiscoveryCandidate]:
                        return [
                            replace(complete, name="西湖", provider_place_id="incomplete",
                                    latitude=latitude, longitude=longitude),
                            complete,
                        ]

                identity = discover_place_identities(
                    direct_user_text="我想去杭州玩两天，已经想去西湖。",
                    city="杭州", provider=PartialProvider(),
                )[0]
                self.assertEqual([o.provider_place_id for o in identity.confirmation_options],
                                 ["amap-west-lake"])
                suggestions = search_place_identity_suggestions(identity=identity, provider=PartialProvider())
                self.assertEqual(suggestions.recommended_provider_place_id, "amap-west-lake")
                confirmed = confirm_place_identity(identity=identity,
                    provider_place_id="amap-west-lake", provider=PartialProvider())
                self.assertEqual(confirmed.resolution_status, "verified")
                self.assertEqual(identity.resolution_status, "ambiguous")

    def test_destination_duration_phrase_is_not_a_fake_poi(self) -> None:
        identities = discover_place_identities(
            direct_user_text="我想去西安玩两天。",
            city="西安",
            provider=StaticPoiProvider(),
        )
        self.assertEqual(identities, [])

    def test_discovery_never_silently_promotes_direct_must_visit_place(self) -> None:
        identities = discover_place_identities(
            direct_user_text="我想去杭州玩两天，已经想去西湖。",
            city="杭州",
            provider=StaticPoiProvider(),
        )
        west_lake = next(item for item in identities if item.original_name == "西湖")
        self.assertEqual(west_lake.ownership, "must")
        self.assertEqual(west_lake.resolution_status, "ambiguous")
        self.assertEqual([item.provider_place_id for item in west_lake.confirmation_options], ["amap-west-lake", "amap-fountain"])
        self.assertIsNone(west_lake.latitude)

    def test_discovery_preserves_explicit_places_when_legacy_compiler_limit_is_exceeded(self) -> None:
        identities = discover_place_identities(
            direct_user_text=(
                "我想去重庆玩 3 天。已经确定想去洪崖洞、解放碑、李子坝轻轨站、鹅岭二厂、"
                "山城步道、南山一棵树观景台、磁器口、长江索道、罗汉寺。"
                "请按 Day 1 / Day 2 / Day 3 输出，每个地点说明推荐原因、预计停留时长、与下一站的交通方式。"
            ),
            city="重庆",
            provider=StaticPoiProvider(),
        )

        self.assertEqual(
            [identity.original_name for identity in identities],
            [
                "洪崖洞",
                "解放碑",
                "李子坝轻轨站",
                "鹅岭二厂",
                "山城步道",
                "南山一棵树观景台",
                "磁器口",
                "长江索道",
                "罗汉寺",
            ],
        )
        self.assertTrue(all(identity.ownership == "must" for identity in identities))

    def test_confirm_rehydrates_provider_identity_not_client_geometry(self) -> None:
        identity = discover_place_identities(
            direct_user_text="我想去杭州玩两天，已经想去西湖。",
            city="杭州",
            provider=StaticPoiProvider(),
        )[0]
        confirmed = confirm_place_identity(
            identity=identity,
            provider_place_id="amap-west-lake",
            provider=StaticPoiProvider(),
        )
        self.assertEqual(confirmed.resolution_status, "verified")
        self.assertEqual(confirmed.provider, "amap")
        self.assertEqual(confirmed.provider_place_id, "amap-west-lake")
        self.assertEqual((confirmed.latitude, confirmed.longitude), (30.235, 120.148))
        self.assertEqual(confirmed.confirmation_options, [])

    def test_unknown_provider_selection_is_rejected(self) -> None:
        identity = discover_place_identities(
            direct_user_text="我想去杭州玩两天，已经想去西湖。",
            city="杭州",
            provider=StaticPoiProvider(),
        )[0]
        with self.assertRaisesRegex(PlaceIdentityResolutionError, "place_identity_selection_not_found"):
            confirm_place_identity(
                identity=identity,
                provider_place_id="tampered-browser-id",
                provider=StaticPoiProvider(),
            )

    def test_manual_search_ranks_a_provider_suggestion_without_confirming_it(self) -> None:
        class QueryAwareProvider(StaticPoiProvider):
            def search_text(self, *, keyword: str, city: str, offset: int) -> list[PoiDiscoveryCandidate]:
                if keyword == "十八梯":
                    return [
                        PoiDiscoveryCandidate(
                            name="十八梯传统风貌区", address="重庆市渝中区十八梯", type="风景名胜", typecode="110000",
                            business_area="重庆", latitude=29.553, longitude=106.574, provider_place_id="amap-shibati",
                        ),
                        PoiDiscoveryCandidate(
                            name="重庆十八梯", address="重庆市渝中区", type="商圈", typecode="060000",
                            business_area="重庆", latitude=29.554, longitude=106.575, provider_place_id="amap-shibati-nearby",
                        ),
                    ]
                return super().search_text(keyword=keyword, city=city, offset=offset)

        identity = discover_place_identities(
            direct_user_text="我想去重庆玩三天，已经想去山城步道。",
            city="重庆",
            provider=QueryAwareProvider(),
        )[0]

        suggestions = search_place_identity_suggestions(
            identity=identity,
            query="十八梯",
            provider=QueryAwareProvider(),
        )

        self.assertEqual(suggestions.query, "十八梯")
        self.assertEqual(suggestions.recommended_provider_place_id, "amap-shibati")
        self.assertEqual([item.provider_place_id for item in suggestions.options], ["amap-shibati", "amap-shibati-nearby"])
        self.assertEqual(identity.resolution_status, "ambiguous")

        confirmed = confirm_place_identity(
            identity=identity,
            provider_place_id="amap-shibati",
            search_query="十八梯",
            provider=QueryAwareProvider(),
        )
        self.assertEqual(confirmed.canonical_name, "十八梯传统风貌区")
        self.assertEqual(confirmed.provider_place_id, "amap-shibati")

    def test_manual_search_does_not_misrepresent_provider_outage_as_no_candidates(self) -> None:
        identity = discover_place_identities(
            direct_user_text="我想去杭州玩两天，已经想去西湖。",
            city="杭州",
            provider=StaticPoiProvider(),
        )[0]

        class UnavailableProvider(StaticPoiProvider):
            def search_text(self, *, keyword: str, city: str, offset: int) -> list[PoiDiscoveryCandidate]:
                raise PoiDiscoveryUnavailable("provider timeout")

        with self.assertRaisesRegex(PlaceIdentityResolutionError, "place_identity_provider_unavailable"):
            search_place_identity_suggestions(
                identity=identity,
                query="西湖",
                provider=UnavailableProvider(),
            )
