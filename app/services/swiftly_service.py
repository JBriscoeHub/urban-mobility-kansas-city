import os
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import streamlit as st
from google.protobuf.message import DecodeError
from google.transit import gtfs_realtime_pb2


VEHICLE_POSITIONS_URL = (
    "https://api.goswift.ly/real-time/kcata/gtfs-rt-vehicle-positions"
)
TRIP_UPDATES_URL = "https://api.goswift.ly/real-time/kcata/gtfs-rt-trip-updates"
REQUEST_TIMEOUT_SECONDS = 10
FEED_CACHE_TTL_SECONDS = 90


class SwiftlyAPIError(Exception):
    """Raised when a Swiftly feed cannot be fetched or decoded."""


def get_swiftly_api_key() -> str:
    api_key = os.environ.get("SWIFTLY_API_KEY", "").strip()
    if api_key:
        return api_key

    try:
        return str(st.secrets.get("SWIFTLY_API_KEY", "")).strip()
    except FileNotFoundError:
        return ""


def _request_feed(url: str, api_key: str) -> gtfs_realtime_pb2.FeedMessage:
    request = Request(
        url,
        headers={
            "Authorization": api_key,
            "Accept": "application/x-protobuf",
        },
    )
    try:
        with urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            payload = response.read()
    except HTTPError as error:
        if error.code in (401, 403):
            message = "Swiftly rejected the API key. Check the key and its access."
        elif error.code == 429:
            message = "Swiftly rate limit reached. Wait before the next refresh."
        else:
            message = f"Swiftly returned HTTP {error.code}."
        raise SwiftlyAPIError(message) from error
    except URLError as error:
        raise SwiftlyAPIError(
            f"Unable to reach the Swiftly feed: {error.reason}"
        ) from error

    feed = gtfs_realtime_pb2.FeedMessage()
    try:
        feed.ParseFromString(payload)
    except DecodeError as error:
        raise SwiftlyAPIError(
            "Swiftly returned an invalid GTFS-Realtime feed."
        ) from error
    if not feed.HasField("header") or not feed.header.gtfs_realtime_version:
        raise SwiftlyAPIError("Swiftly returned a feed without a valid GTFS-RT header.")
    return feed


def _format_timestamp(timestamp: int) -> str:
    return datetime.fromtimestamp(timestamp, timezone.utc).isoformat()


def _decode_vehicle_positions(feed: gtfs_realtime_pb2.FeedMessage) -> list[dict]:
    records = []
    for entity in feed.entity:
        if not entity.HasField("vehicle"):
            continue

        vehicle = entity.vehicle
        if not vehicle.HasField("position"):
            continue

        latitude = vehicle.position.latitude
        longitude = vehicle.position.longitude
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            continue
        if latitude == 0 and longitude == 0:
            continue

        vehicle_id = (
            vehicle.vehicle.id
            if vehicle.HasField("vehicle") and vehicle.vehicle.id
            else entity.id
        )
        records.append(
            {
                "vehicle_id": vehicle_id,
                "route_id": vehicle.trip.route_id if vehicle.HasField("trip") else "",
                "trip_id": vehicle.trip.trip_id if vehicle.HasField("trip") else "",
                "latitude": latitude,
                "longitude": longitude,
                "updated_at": (
                    _format_timestamp(vehicle.timestamp)
                    if vehicle.HasField("timestamp")
                    else _format_timestamp(feed.header.timestamp)
                    if feed.header.HasField("timestamp")
                    else ""
                ),
            }
        )
    return records


def _decode_trip_updates(feed: gtfs_realtime_pb2.FeedMessage) -> list[dict]:
    records = []
    for entity in feed.entity:
        if not entity.HasField("trip_update"):
            continue

        trip_update = entity.trip_update
        next_stop = next(
            (
                stop_update
                for stop_update in trip_update.stop_time_update
                if stop_update.HasField("arrival")
                or stop_update.HasField("departure")
            ),
            None,
        )
        if next_stop is None:
            continue

        event = (
            next_stop.arrival
            if next_stop.HasField("arrival")
            else next_stop.departure
        )
        records.append(
            {
                "route_id": trip_update.trip.route_id,
                "trip_id": trip_update.trip.trip_id,
                "stop_id": next_stop.stop_id,
                "arrival_time": (
                    _format_timestamp(event.time) if event.HasField("time") else ""
                ),
                "delay_seconds": event.delay if event.HasField("delay") else None,
            }
        )
    return records


@st.cache_data(ttl=FEED_CACHE_TTL_SECONDS, show_spinner=False)
def _cached_vehicle_positions(api_key: str) -> tuple[list[dict], str | None]:
    try:
        return _decode_vehicle_positions(
            _request_feed(VEHICLE_POSITIONS_URL, api_key)
        ), None
    except SwiftlyAPIError as error:
        return [], str(error)


@st.cache_data(ttl=FEED_CACHE_TTL_SECONDS, show_spinner=False)
def _cached_trip_updates(api_key: str) -> tuple[list[dict], str | None]:
    try:
        return _decode_trip_updates(_request_feed(TRIP_UPDATES_URL, api_key)), None
    except SwiftlyAPIError as error:
        return [], str(error)


def fetch_vehicle_positions(api_key: str) -> list[dict]:
    records, error = _cached_vehicle_positions(api_key)
    if error:
        raise SwiftlyAPIError(error)
    return records


def fetch_trip_updates(api_key: str) -> list[dict]:
    records, error = _cached_trip_updates(api_key)
    if error:
        raise SwiftlyAPIError(error)
    return records
