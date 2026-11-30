from pathlib import Path
import pandas as pd


def get_demo_vehicle_positions() -> list[dict]: 
    """
    Return simulated Kansas City vehicle positions.
    """


    vehicles = [
        {
            "vehicle_id": "DEMO-001",
            "route_id": "MAX",
            "latitude": 39.0997,
            "longitude": -94.5786
        },
        {
            "vehicle_id": "DEMO-002",
            "route_id": "47",
            "latitude": 39.1045,
            "longitude": -94.5830
        },
        {
            "vehicle_id": "DEMO-003",
            "route_id": "51",
            "latitude": 39.0910,
            "longitude": -94.5750
        },
        {
            "vehicle_id": "DEMO-004",
            "route_id": "MAX",
            "latitude": 39.1070,
            "longitude": -94.5700
        },
        {
            "vehicle_id": "DEMO-005",
            "route_id": "47",
            "latitude": 39.0950,
            "longitude": -94.5900
        }
    ]

    return vehicles

PROJECT_ROOT = Path(__file__).resolve().parents[2]
GTFS_DIR = PROJECT_ROOT / "data" / "ridekc_gtfs"


def load_gtfs_tables():
    required_files = ("routes.txt", "trips.txt", "shapes.txt")
    invalid_files = [
        name
        for name in required_files
        if not (GTFS_DIR / name).is_file() or (GTFS_DIR / name).stat().st_size == 0
    ]
    if invalid_files:
        raise ValueError(
            f"GTFS data is missing or empty: {', '.join(invalid_files)}. "
            f"Download and extract a valid GTFS Schedule feed into {GTFS_DIR}."
        )

    routes = pd.read_csv(GTFS_DIR / "routes.txt", dtype={"route_id": "string"})
    trips = pd.read_csv(
        GTFS_DIR / "trips.txt",
        dtype={"route_id": "string", "shape_id": "string"},
    )
    shapes = pd.read_csv(GTFS_DIR / "shapes.txt", dtype={"shape_id": "string"})

    required_columns = {
        "routes.txt": (routes, {"route_id"}),
        "trips.txt": (trips, {"route_id", "shape_id"}),
        "shapes.txt": (
            shapes,
            {"shape_id", "shape_pt_sequence", "shape_pt_lat", "shape_pt_lon"},
        ),
    }
    for filename, (table, columns) in required_columns.items():
        missing_columns = columns - set(table.columns)
        if missing_columns:
            raise ValueError(
                f"{filename} is missing required GTFS columns: "
                f"{', '.join(sorted(missing_columns))}."
            )

    return routes, trips, shapes