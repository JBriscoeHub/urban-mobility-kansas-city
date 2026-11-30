import pandas as pd
import pydeck as pdk
import streamlit as st

from services.data_service import load_gtfs_tables
from services.swiftly_service import (
    SwiftlyAPIError,
    fetch_trip_updates,
    fetch_vehicle_positions,
    get_swiftly_api_key,
)

st.title("Kansas City Transit Live Tracking")
st.write(
    "Follow current KCATA vehicle locations and trip updates alongside "
    "scheduled route shapes."
)


@st.fragment(run_every="20s")
def update_dashboard():
    routes = trips = shapes = None
    try:
        routes, trips, shapes = load_gtfs_tables()
    except (FileNotFoundError, ValueError) as error:
        st.warning(f"Scheduled route shapes are unavailable: {error}")

    api_key = get_swiftly_api_key()
    vehicles = []
    trip_updates = []
    if not api_key:
        st.info(
            "Add your Swiftly API key as `SWIFTLY_API_KEY` in the environment "
            "or in `.streamlit/secrets.toml` to enable live data."
        )
    else:
        try:
            vehicles = fetch_vehicle_positions(api_key)
        except SwiftlyAPIError as error:
            st.error(f"Could not load vehicle positions: {error}")
        try:
            trip_updates = fetch_trip_updates(api_key)
        except SwiftlyAPIError as error:
            st.error(f"Could not load trip updates: {error}")

    route_labels = {}
    if routes is not None:
        for route in routes.to_dict("records"):
            route_id = str(route["route_id"])
            parts = [
                str(value).strip()
                for value in (
                    route.get("route_short_name"),
                    route.get("route_long_name"),
                )
                if pd.notna(value) and str(value).strip()
            ]
            route_labels[route_id] = " — ".join(parts) or route_id

    live_route_ids = {
        str(record["route_id"])
        for record in [*vehicles, *trip_updates]
        if record.get("route_id")
    }
    for route_id in live_route_ids:
        route_labels.setdefault(route_id, route_id)

    selected_route = None
    if route_labels:
        selected_route = st.selectbox(
            "Filter by route",
            [None, *sorted(route_labels)],
            format_func=lambda value: (
                "All routes" if value is None else route_labels[value]
            ),
        )

    filtered_vehicles = [
        vehicle
        for vehicle in vehicles
        if selected_route is None or vehicle["route_id"] == selected_route
    ]
    filtered_updates = [
        update
        for update in trip_updates
        if selected_route is None or update["route_id"] == selected_route
    ]

    vehicle_col, trip_col, cache_col = st.columns(3)
    vehicle_col.metric("Live vehicles", len(filtered_vehicles))
    trip_col.metric("Trips with updates", len(filtered_updates))
    cache_col.metric("Feed cache", "90 seconds")

    layers = []
    if selected_route is not None and trips is not None and shapes is not None:
        shape_ids = trips.loc[
            trips["route_id"] == selected_route, "shape_id"
        ].dropna().unique()
        route_shapes = shapes[shapes["shape_id"].isin(shape_ids)].sort_values(
            ["shape_id", "shape_pt_sequence"]
        )
        paths = [
            {"path": group[["shape_pt_lon", "shape_pt_lat"]].values.tolist()}
            for _, group in route_shapes.groupby("shape_id")
        ]
        if paths:
            layers.append(
                pdk.Layer(
                    "PathLayer",
                    data=paths,
                    get_path="path",
                    get_color=[20, 120, 200],
                    get_width=4,
                    width_min_pixels=2,
                )
            )
        else:
            st.info("No scheduled shape is available for this route.")

    if filtered_vehicles:
        layers.append(
            pdk.Layer(
                "ScatterplotLayer",
                data=filtered_vehicles,
                get_position="[longitude, latitude]",
                get_fill_color=[230, 70, 50],
                get_radius=55,
                radius_min_pixels=6,
                radius_max_pixels=12,
                pickable=True,
            )
        )

    if layers:
        deck = pdk.Deck(
            layers=layers,
            initial_view_state=pdk.ViewState(
                latitude=39.10,
                longitude=-94.58,
                zoom=11,
            ),
        )
        st.pydeck_chart(deck, use_container_width=True)
    elif api_key:
        st.info("No vehicle positions or scheduled route shapes are available.")

    if filtered_vehicles:
        st.subheader("Vehicle positions")
        st.dataframe(
            pd.DataFrame(filtered_vehicles)[
                [
                    "vehicle_id",
                    "route_id",
                    "trip_id",
                    "latitude",
                    "longitude",
                    "updated_at",
                ]
            ],
            hide_index=True,
            use_container_width=True,
        )

    if filtered_updates:
        st.subheader("Current trip updates")
        st.dataframe(
            pd.DataFrame(filtered_updates)[
                ["route_id", "trip_id", "stop_id", "arrival_time", "delay_seconds"]
            ],
            hide_index=True,
            use_container_width=True,
        )

    st.caption(
        "Swiftly feeds are cached for 90 seconds to stay comfortably below "
        "the 180-request-per-15-minute limit."
    )


update_dashboard()
