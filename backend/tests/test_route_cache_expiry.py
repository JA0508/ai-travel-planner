from unittest.mock import patch

import pytest

from app.services import amap_direction as routes


@pytest.mark.parametrize("mode", ["walk", "drive", "transit"])
def test_expired_route_is_refetched_and_failure_does_not_reuse_stale_data(mode):
    payload = {"route": {"paths": [{"distance": "100", "duration": "60"}],
                         "transits": [{"distance": "100", "duration": "60"}]}}
    with patch.dict(routes.ROUTE_CACHE, {}, clear=True), patch.object(
        routes, "require_amap_api_key", return_value="test-placeholder"
    ), patch.object(routes, "call_amap_route_api", side_effect=[
        payload, routes.RoutePlanningError("temporary failure"), payload,
    ]) as provider, patch("time.monotonic", return_value=0) as clock:
        args = dict(mode=mode, origin_lat=30, origin_lng=120, dest_lat=30.1, dest_lng=120.1, city="杭州")
        assert routes.get_route(**args)["duration_s"] == 60
        clock.return_value = 10
        assert routes.get_route(**args)["duration_s"] == 60
        assert provider.call_count == 1
        clock.return_value = 300
        with pytest.raises(routes.RoutePlanningError, match="temporary failure"):
            routes.get_route(**args)
        assert routes.get_route(**args)["duration_s"] == 60
        assert provider.call_count == 3
