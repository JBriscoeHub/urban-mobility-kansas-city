import unittest
from urllib.error import HTTPError
from unittest.mock import patch

from google.transit import gtfs_realtime_pb2

from app.services.swiftly_service import (
    TRIP_UPDATES_URL,
    VEHICLE_POSITIONS_URL,
    SwiftlyAPIError,
    _cached_vehicle_positions,
    _decode_trip_updates,
    _decode_vehicle_positions,
    _request_feed,
    fetch_vehicle_positions,
)


class SwiftlyFeedDecodingTests(unittest.TestCase):
    def test_decodes_vehicle_position_and_uses_feed_timestamp(self):
        feed = gtfs_realtime_pb2.FeedMessage()
        feed.header.gtfs_realtime_version = "2.0"
        feed.header.timestamp = 1_700_000_000
        vehicle = feed.entity.add().vehicle
        vehicle.vehicle.id = "bus-12"
        vehicle.trip.route_id = "MAX"
        vehicle.trip.trip_id = "trip-4"
        vehicle.position.latitude = 39.1
        vehicle.position.longitude = -94.58

        [position] = _decode_vehicle_positions(feed)
        self.assertEqual(position["vehicle_id"], "bus-12")
        self.assertEqual(position["route_id"], "MAX")
        self.assertEqual(position["trip_id"], "trip-4")
        self.assertAlmostEqual(position["latitude"], 39.1, places=5)
        self.assertAlmostEqual(position["longitude"], -94.58, places=5)
        self.assertEqual(position["updated_at"], "2023-11-14T22:13:20+00:00")

    def test_skips_missing_or_invalid_vehicle_positions(self):
        feed = gtfs_realtime_pb2.FeedMessage()
        feed.header.gtfs_realtime_version = "2.0"
        feed.entity.add().vehicle
        invalid = feed.entity.add().vehicle
        invalid.position.latitude = 0
        invalid.position.longitude = 0

        self.assertEqual(_decode_vehicle_positions(feed), [])

    def test_decodes_next_trip_stop_update(self):
        feed = gtfs_realtime_pb2.FeedMessage()
        feed.header.gtfs_realtime_version = "2.0"
        trip_update = feed.entity.add().trip_update
        trip_update.trip.route_id = "47"
        trip_update.trip.trip_id = "trip-9"
        stop_update = trip_update.stop_time_update.add()
        stop_update.stop_id = "stop-2"
        stop_update.arrival.time = 1_700_000_000
        stop_update.arrival.delay = 120

        self.assertEqual(
            _decode_trip_updates(feed),
            [
                {
                    "route_id": "47",
                    "trip_id": "trip-9",
                    "stop_id": "stop-2",
                    "arrival_time": "2023-11-14T22:13:20+00:00",
                    "delay_seconds": 120,
                }
            ],
        )

    @patch("app.services.swiftly_service.urlopen")
    def test_request_uses_authorization_header_and_feed_url(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        feed = gtfs_realtime_pb2.FeedMessage()
        feed.header.gtfs_realtime_version = "2.0"
        response.read.return_value = feed.SerializeToString()

        _request_feed(VEHICLE_POSITIONS_URL, "test-key")

        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, VEHICLE_POSITIONS_URL)
        self.assertEqual(request.get_header("Authorization"), "test-key")
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 10)
        self.assertNotEqual(VEHICLE_POSITIONS_URL, TRIP_UPDATES_URL)

    @patch("app.services.swiftly_service.urlopen")
    def test_rejects_feed_without_header(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        response.read.return_value = b""

        with self.assertRaisesRegex(SwiftlyAPIError, "valid GTFS-RT header"):
            _request_feed(VEHICLE_POSITIONS_URL, "test-key")

    @patch("app.services.swiftly_service.urlopen")
    def test_caches_request_errors(self, urlopen):
        _cached_vehicle_positions.clear()
        urlopen.side_effect = HTTPError(
            VEHICLE_POSITIONS_URL, 429, "Too Many Requests", {}, None
        )

        with self.assertRaisesRegex(SwiftlyAPIError, "rate limit"):
            fetch_vehicle_positions("failure-cache-test-key")
        with self.assertRaisesRegex(SwiftlyAPIError, "rate limit"):
            fetch_vehicle_positions("failure-cache-test-key")

        self.assertEqual(urlopen.call_count, 1)
        _cached_vehicle_positions.clear()


if __name__ == "__main__":
    unittest.main()
