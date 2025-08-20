import math
from typing import Dict, List, Literal, Tuple

import pandas as pd


BrickOrientation = Literal["X", "Y"]


def meters_to_cells(value_m: float, cell_size_m: float) -> int:
    """Convert meters to integer cell count with tolerance checks."""
    cells = round(value_m / cell_size_m)
    if not math.isclose(value_m, cells * cell_size_m, rel_tol=0.0, abs_tol=1e-9):
        raise ValueError(
            f"Value {value_m} m is not a multiple of cell size {cell_size_m} m."
        )
    return cells


def generate_bricks(
    L: float,
    W: float,
    H: float,
    brick_length: float,
    brick_width: float,
    brick_height: float,
    wall_thickness: float,
) -> List[Tuple[float, float, float, BrickOrientation]]:
    """
    Generate brick placements for a hollow cuboid with uniform wall thickness.

    Strategy:
    - Use a 0.1 m voxel grid (because all dimensions are multiples of 0.1 m).
    - Each brick is a domino occupying 2x1x1 cells in the XY plane (no Z-oriented bricks).
    - Walls (front/back) use X-oriented bricks; walls (left/right) use Y-oriented bricks;
      slabs (top/bottom) alternate X then Y per layer for bond.
    - Avoid double-counting at corners by prioritizing front/back strips first, then left/right.

    Returns a list of tuples: (x_m, y_m, z_m, orientation), where (x,y,z) is the brick's
    minimum corner coordinate in meters.
    """

    # Validate brick dimensions are compatible with a 0.1 m grid
    cell_m = 0.1
    if not (
        math.isclose(brick_length, 2 * cell_m)
        and math.isclose(brick_width, cell_m)
        and math.isclose(brick_height, cell_m)
    ):
        raise ValueError(
            "This generator assumes brick 0.2 x 0.1 x 0.1 m (L x W x H) exactly."
        )

    # Convert dimensions to grid cells
    Lc = meters_to_cells(L, cell_m)
    Wc = meters_to_cells(W, cell_m)
    Hc = meters_to_cells(H, cell_m)
    Tc = meters_to_cells(wall_thickness, cell_m)

    if Tc != 2:
        raise ValueError("This generator assumes wall thickness of exactly 0.2 m (2 cells).")

    # Sanity checks on parity for perfect tiling
    if Lc % 2 != 0 or Wc % 2 != 0:
        raise ValueError("Outer L and W must be multiples of 0.2 m for perfect tiling.")

    # Helper to append a brick given integer cell origin and orientation
    bricks: List[Tuple[float, float, float, BrickOrientation]] = []

    def add_brick(cell_x: int, cell_y: int, cell_z: int, orientation: BrickOrientation) -> None:
        x_m = cell_x * cell_m
        y_m = cell_y * cell_m
        z_m = cell_z * cell_m
        bricks.append((x_m, y_m, z_m, orientation))

    # --- Bottom slab: z in {0, 1} ---
    # Alternate orientations per layer for simple bond
    for z in range(Tc):
        orientation: BrickOrientation = "X" if (z % 2 == 0) else "Y"
        if orientation == "X":
            for y in range(Wc):
                for x in range(0, Lc, 2):
                    add_brick(x, y, z, "X")
        else:  # orientation == "Y"
            for x in range(Lc):
                for y in range(0, Wc, 2):
                    add_brick(x, y, z, "Y")

    # --- Middle vertical walls: z in {2 .. Hc-3} ---
    for z in range(Tc, Hc - Tc):
        # Front strip: y in {0,1}, oriented X
        for y in range(Tc):
            for x in range(0, Lc, 2):
                add_brick(x, y, z, "X")

        # Back strip: y in {Wc-2,Wc-1}, oriented X
        for y in range(Wc - Tc, Wc):
            for x in range(0, Lc, 2):
                add_brick(x, y, z, "X")

        # Left strip: x in {0,1}, oriented Y, skipping the front/back rows to avoid corners
        for x in range(Tc):
            for y in range(Tc, Wc - Tc, 2):
                add_brick(x, y, z, "Y")

        # Right strip: x in {Lc-2,Lc-1}, oriented Y, skipping the front/back rows to avoid corners
        for x in range(Lc - Tc, Lc):
            for y in range(Tc, Wc - Tc, 2):
                add_brick(x, y, z, "Y")

    # --- Top slab: z in {Hc-2, Hc-1} ---
    for zi, z in enumerate(range(Hc - Tc, Hc)):
        # Keep alternation consistent with bottom layers
        orientation = "X" if (zi % 2 == 0) else "Y"
        if orientation == "X":
            for y in range(Wc):
                for x in range(0, Lc, 2):
                    add_brick(x, y, z, "X")
        else:
            for x in range(Lc):
                for y in range(0, Wc, 2):
                    add_brick(x, y, z, "Y")

    return bricks


def main() -> None:
    # 1. Define brick + cuboid parameters
    brick_length = 0.2  # m
    brick_width = 0.1   # m
    brick_height = 0.1  # m
    wall_thickness = 0.2

    num_bricks_expected = 10000

    # Outer dimensions (provided)
    L = 3.4
    W = 4.0
    H = 5.6

    # 2. Generate bricks
    bricks = generate_bricks(
        L=L,
        W=W,
        H=H,
        brick_length=brick_length,
        brick_width=brick_width,
        brick_height=brick_height,
        wall_thickness=wall_thickness,
    )

    # 3. Store results in Pandas DataFrame
    df = pd.DataFrame(bricks, columns=["x", "y", "z", "orientation"])

    # Basic validation
    if len(df) != num_bricks_expected:
        raise AssertionError(
            f"Generated {len(df)} bricks, expected {num_bricks_expected}."
        )

    # 4. Print sample rows and summary
    print(df.head(20))
    print("\nSummary:")
    print({
        "total_bricks": len(df),
        "unique_orientations": sorted(df["orientation"].unique().tolist()),
        "LWH_m": (L, W, H),
        "wall_thickness_m": wall_thickness,
    })

    # 5. (Optional) Save full list
    # df.to_csv("bricks.csv", index=False)


if __name__ == "__main__":
    main()


