"""Python script to generate a point cloud model of a wall used in timber construction. Developed for usage within Blender bpy environment."""

import json
import math
import os
import random
import shutil
from collections import defaultdict
from random import randint
from typing import Any

import bpy  # Available via Blender.

# Install dependencies inside Blender Python environment.
import pip

pip.main(["install", "pyvista"])
pip.main(["install", "numpy-stl"])
pip.main(["install", "mathutils"])

import numpy as np
import pyvista as pv
from mathutils import Euler
from stl import mesh

# Basics.
PATH_PREFIX = ""  # TODO: Set output path prefix.

# Base model parameters.
SIZE_X = 25  # Board width.
SIZE_Y = 50  # Board height.
JITTER_RANGE = 0.2  # Range of jitter for points on plane.
Z_RANGE = 0.1  # Range of points on z-axis.

# Value ranges for base model cutting. Values outside range would lead to splitting base model in two parts.
CUTTING_MAP = {
    (0.4, 0.45): (12.5, 15),
    (0.35, 0.4): (10, 20),
    (0.3, 0.35): (7.5, 25),
    (0.25, 0.3): (5, 30),
    (0.2, 0.25): (5, 30),
    (0.15, 0.2): (7.5, 25),
    (0.1, 0.15): (10, 20),
    (0.05, 0.1): (12.5, 15),
}

# Feature metadata.
FEATURE_MAP = {
    "bevel": {"id": 0, "min": 0, "max": 1},
    "cutout": {"id": 1, "min": 1, "max": 2},
    "hole": {"id": 2, "min": 1, "max": 2},
}


def console_write(text: str) -> None:
    """Write to the integrated Blender UI console.

    :param text: Message.
    """

    def console_get() -> Any:
        """Get integrated console parameters.

        :return: Console parameters.
        """
        for area in bpy.context.screen.areas:
            if area.type == "CONSOLE":
                for space in area.spaces:
                    if space.type == "CONSOLE":
                        for region in area.regions:
                            if region.type == "WINDOW":
                                return area, space, region
        return None, None, None

    area, space, region = console_get()
    if space is None:
        return

    context_override = bpy.context.copy()
    context_override.update(
        {
            "space": space,
            "area": area,
            "region": region,
        }
    )
    with bpy.context.temp_override(**context_override):
        for line in str(text).split("\n"):
            bpy.ops.console.scrollback_append(text=line, type="OUTPUT")


def create_directory(path: str) -> None:
    """Create a directory if not already existing.

    :param path: Path of directory to create.
    """
    if not os.path.exists(path):
        os.makedirs(path)


def delete_directory(path: str) -> None:
    """Delete a directory if it exists.

    :param path: Path of directory to delete.
    """
    if os.path.exists(path):
        shutil.rmtree(path)


def clean_workspace() -> None:
    """Clean up Blender workspace."""
    # Remove all objects to get a clean workspace.
    try:
        with bpy.context.temp_override(selected_objects=[object for object in bpy.context.scene.objects]):
            bpy.ops.object.delete()
    except Exception:
        # Context error because in wrong (EDIT) mode.
        bpy.ops.object.mode_set(mode="OBJECT")
        with bpy.context.temp_override(selected_objects=[object for object in bpy.context.scene.objects]):
            bpy.ops.object.delete()


def load_stl(path: str, file_name: str) -> Any:
    """Load an STL model into Blender.

    :param path: Path to STL file.
    :param file_name: File name used to load within Blender.
    :return: Blender object.
    """
    bpy.ops.wm.stl_import(filepath=path)
    model = bpy.data.objects[file_name]
    return model


def export_point_cloud(file_name: str) -> None:
    """Export an STL model to a point cloud in PLY format.

    :param file_name: File name of STL model in 'tmp' directory.
    """
    mesh_object = mesh.Mesh.from_file(f"{PATH_PREFIX}/tmp/{file_name}.stl")
    unique_vectors = np.unique(mesh_object.vectors.reshape([int(mesh_object.vectors.size / 3), 3]), axis=0)

    # PLY header.
    header = (
        "ply\n"
        "format ascii 1.0\n"
        f"element vertex {len(unique_vectors)}\n"
        "property float x\n"
        "property float y\n"
        "property float z\n"
        "end_header"
    )

    # Write coordinates to PLY file.
    body = ""
    for point in unique_vectors:
        body += f"{point[0]} {point[1]} {point[2]}\n"

    with open(f"{PATH_PREFIX}/output/model.ply", "w") as f:
        f.write(header + "\n")
        f.write(body)


def set_rotation(blender_object: Any, rotation: list[float]) -> None:
    """Set rotation of a Blender object.

    :param blender_object: The object to rotate.
    :param rotation: The rotation in range 0-1 as a list for XYZ.
    """
    full_rotation = 2 * math.pi
    rotation = (entry * full_rotation for entry in rotation)
    blender_object.rotation_euler = Euler(rotation, "XYZ")


def get_dimensions(file_name: str) -> tuple[float, float, float, float, float, float]:
    """Get dimensions of an STL file.

    :param file_name: File name of STL file in 'tmp' directory.
    :return: Min/Max dimensions for XYZ.
    """
    mesh_object = mesh.Mesh.from_file(f"{PATH_PREFIX}/tmp/{file_name}.stl")
    unique_vectors = np.unique(mesh_object.vectors.reshape([int(mesh_object.vectors.size / 3), 3]), axis=0)

    xs = []
    ys = []
    zs = []
    for vector in unique_vectors:
        xs.append(vector[0])
        ys.append(vector[1])
        zs.append(vector[2])

    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def highlight_vertices(blender_object: Any, vertices: list[Any]) -> None:
    """Highlight vertices of a blender object in UI.

    :param blender_object: The blender object the vertices relate to.
    :param vertices: Vertices to highlight.
    """
    # Deselect all vertices.
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="VERT")
    bpy.ops.mesh.select_all(action="DESELECT")

    # Select (highlight) all machining feature vertices.
    bpy.ops.object.mode_set(mode="OBJECT")

    for vertex in blender_object.data.vertices:
        if tuple(vertex.co) in list(set(vertices)):
            vertex.select = True

    bpy.ops.object.mode_set(mode="EDIT")


def create_base_model() -> None:
    """Create a base model (mesh plane) as an STL file.

    Further operations like cutting are applied to this base model.
    Creation is based on global variables.
    """
    # Scale factor to compensate for overlapping size due to jitter.
    scale_factor_x = SIZE_X / (SIZE_X + JITTER_RANGE)
    scale_factor_y = SIZE_Y / (SIZE_Y + JITTER_RANGE)

    num_points_x = randint(SIZE_X, SIZE_X * 2)
    num_points_y = randint(SIZE_Y, SIZE_Y * 2)

    # Create a list of points with variable coordinates.
    points = []
    for iteration_x in range(num_points_x + 1):
        x = (SIZE_X / num_points_x) * iteration_x
        for iteration_y in range(num_points_y + 1):
            y = (SIZE_Y / num_points_y) * iteration_y
            z = randint(0, int(Z_RANGE * 100)) / 100
            # Add jitter for more variation.
            jitter = randint(0, int(JITTER_RANGE * 100)) / 100 - (JITTER_RANGE / 2)
            # Add offset so that points are in first quadrant.
            offset = jitter + (JITTER_RANGE / 2)
            point = [(x + offset) * scale_factor_x, (y + offset) * scale_factor_y, z]
            points.append(point)

    cloud = pv.PolyData(points)
    volume = cloud.delaunay_2d(alpha=1.0)  # Triangulate points to get a mesh.
    shell = volume.extract_geometry()
    shell.save(f"{PATH_PREFIX}/tmp/model.stl")


def get_intersect_vertices(feature_kind: str, params: dict[str, Any]) -> set[Any]:
    """Get intersection vertices of a base model with a feature with given feature parameters like rotation.

    Loads STL model from 'tmp' directory and creates the feature using blender primitives.

    :param feature_kind: Kind of feature: bevel, hole or cutout (rectangle).
    :param params: Feature-specific parameters.
    :return: Set of intersection vertices.
    :raises Exception: Unknown feature kind.
    """
    # Add model and machining feature.
    model = load_stl(f"{PATH_PREFIX}/tmp/model.stl", "model")

    if feature_kind == "bevel":
        bpy.ops.mesh.primitive_cube_add(location=params["location"], scale=params["scale"])
        machining_feature = bpy.data.objects["Cube"]
        set_rotation(machining_feature, params["rotation"])
    elif feature_kind == "hole":
        bpy.ops.mesh.primitive_cylinder_add(
            location=params["location"],
            radius=params["radius"],
            vertices=params["vertices"],
        )
        machining_feature = bpy.data.objects["Cylinder"]
    elif feature_kind == "cutout":
        bpy.ops.mesh.primitive_cube_add(location=params["location"], scale=params["scale"])
        machining_feature = bpy.data.objects["Cube"]
    else:
        raise Exception("Unknown feature kind.")

    # Intersection model & machining feature.
    bool_modifier = model.modifiers.new(type="BOOLEAN", name="bool_modifier")
    bool_modifier.object = machining_feature
    bool_modifier.operation = "INTERSECT"
    bool_modifier.solver = "FAST"

    # Apply modifier.
    bpy.context.view_layer.objects.active = model
    bpy.ops.object.modifier_apply(modifier="bool_modifier")

    # Get resulting vertices of intersection.
    intersect_vertices = {tuple(vertex.co) for vertex in model.data.vertices}

    # Remove model and machining feature.
    bpy.ops.object.select_all(action="DESELECT")
    objects = bpy.data.objects
    objects.remove(machining_feature, do_unlink=True)
    objects.remove(model, do_unlink=True)
    return intersect_vertices


def apply_machining_feature(feature_kind: str, params: dict[str, Any]) -> set[Any]:
    """Apply a machining feature to a base model.

    Loads STL model from 'tmp' directory.


    :param feature_kind: Kind of feature to apply.
    :param params: Feature-specific parameters like rotation etc.
    :return: Set of feature vertices.
    :raises Exception: Error during feature application. Must be handled with retries until feature can be applied.
    """
    intersect_vertices = get_intersect_vertices(feature_kind, params)

    if len(intersect_vertices) == 0:
        raise Exception("No intersection.")

    # Add model and machining feature.
    model = load_stl(f"{PATH_PREFIX}/tmp/model.stl", "model")

    if feature_kind == "bevel":
        bpy.ops.mesh.primitive_cube_add(location=params["location"], scale=params["scale"])
        machining_feature = bpy.data.objects["Cube"]
        set_rotation(machining_feature, params["rotation"])
    elif feature_kind == "hole":
        bpy.ops.mesh.primitive_cylinder_add(
            location=params["location"], radius=params["radius"], vertices=params["vertices"]
        )
        machining_feature = bpy.data.objects["Cylinder"]
    elif feature_kind == "cutout":
        bpy.ops.mesh.primitive_cube_add(location=params["location"], scale=params["scale"])
        machining_feature = bpy.data.objects["Cube"]
    else:
        raise Exception("Unknown feature kind.")

    # Get current vertices of model.
    model_vertices = {tuple(vertex.co) for vertex in model.data.vertices}

    # Difference model - machining_feature.
    bool_modifier = model.modifiers.new(type="BOOLEAN", name="bool_modifier")
    bool_modifier.object = machining_feature
    bool_modifier.operation = "DIFFERENCE"
    bool_modifier.solver = "FAST"

    # Apply modifier.
    bpy.context.view_layer.objects.active = model
    bpy.ops.object.modifier_apply(modifier="bool_modifier")

    # Remove machining feature.
    bpy.ops.object.select_all(action="DESELECT")
    objects = bpy.data.objects
    objects.remove(machining_feature, do_unlink=True)

    # Get machining feature vertices.
    feature_vertices = model_vertices & intersect_vertices
    # Add newly created vertices too, as some may be created on flat faces
    # (visible via union/difference modifier) where no intersection occurred.
    feature_vertices |= {tuple(vertex.co) for vertex in model.data.vertices} - model_vertices

    # Check vertices: If feature is added instead of subtracted, feature vertices are higher/lower on Z-Axis.
    # Maybe a problem with face normals in Blender.
    if any([feature_vertex[2] == 1.0 or feature_vertex[2] == -1.0 for feature_vertex in feature_vertices]):
        objects.remove(model, do_unlink=True)
        raise Exception("Error with boolean modifier.")

    # Model STL export.
    bpy.ops.object.mode_set(mode="OBJECT")  # Selects model automatically.
    # Do not use ASCII, vertices are not the same.
    bpy.ops.wm.stl_export(filepath=f"{PATH_PREFIX}/tmp/model.stl", ascii_format=False)

    # Remove model too.
    objects.remove(model, do_unlink=True)
    return feature_vertices


def prepare_feature(kind: str) -> dict[str, Any]:
    """Create random feature parameters.

    :param kind: Kind of feature to create parameters for.
    :return: Dictionary containing parameters like rotation, location etc.
    :raises Exception: Unknown feature kind.
    """
    dimensions = get_dimensions("model")
    location_x = randint(int(dimensions[0]) * 100, int(dimensions[1]) * 100) / 100
    location_y = randint(int(dimensions[2]) * 100, int(dimensions[3]) * 100) / 100

    params = {"location": (location_x, location_y, 0)}

    if kind == "bevel":
        # Rotation range: 0.05 - 0.45.
        rotation_z = randint(50, 450) / 1000
        if rotation_z == 0.25:
            rotation_z += 0.05  # Parallel to x-axis (0.25) is not allowed.

        scale_x = 12.5  # Default for greatest rotation.
        for rotation_range, values in CUTTING_MAP.items():
            if rotation_z in rotation_range:
                scale_x = randint(values[0] * 100, values[1] * 100) / 100
                break

        location_y = random.choice([0, SIZE_Y])
        params.update(
            {"scale": (scale_x, 100, 1), "location": (SIZE_X / 2, location_y, 0), "rotation": (0, 0, rotation_z)}
        )
    elif kind == "hole":
        radius = randint(10, 75) / 100
        vertices = randint(8, 32)
        params.update({"radius": radius, "vertices": vertices})
    elif kind == "cutout":
        scale_x = randint(50, int(dimensions[1] / 2) * 100) / 100
        scale_y = randint(50, int(dimensions[3] / 2) * 100) / 100
        params.update({"scale": (scale_x, scale_y, 1)})
    else:
        raise Exception("Unknown feature kind.")

    return params


def main():
    """Main entrypoint of this script."""
    delete_directory(f"{PATH_PREFIX}/tmp")
    create_directory(f"{PATH_PREFIX}/tmp")
    delete_directory(f"{PATH_PREFIX}/output")
    create_directory(f"{PATH_PREFIX}/output")

    # Prepare workspace and base model.
    clean_workspace()
    create_base_model()

    # Collection of vertices categorized by machining feature for current model.
    feature_vertices_map = []
    # Collection of all feature vertices for highlighting in current model.
    all_feature_vertices = set()

    for feature_kind, info in FEATURE_MAP.items():
        for _ in range(randint(info["min"], info["max"])):
            for attempt in range(50):
                params = prepare_feature(feature_kind)
                try:
                    feature_vertices = apply_machining_feature(feature_kind, params)
                    feature_vertices_map.append([feature_kind, feature_vertices])
                    all_feature_vertices |= feature_vertices
                    break
                except Exception:
                    continue

    model = load_stl(f"{PATH_PREFIX}/tmp/model.stl", "model")

    # Get leftover vertices not present in model anymore and remove them.
    model_vertices = {tuple(vertex.co) for vertex in model.data.vertices}
    leftover_feature_vertices = all_feature_vertices - model_vertices
    all_feature_vertices -= leftover_feature_vertices
    for feature_kind, feature_vertices in feature_vertices_map:
        feature_vertices -= leftover_feature_vertices

    # Create list of vertex feature labels in same order as numpy-stl reads it.
    # Reload model with numpy-stl for correct vertex order when later importing to GNN.
    bpy.ops.wm.stl_export(filepath=f"{PATH_PREFIX}/output/model.stl", ascii_format=False)
    model_ = mesh.Mesh.from_file(f"{PATH_PREFIX}/output/model.stl")
    unique_vertices = np.unique(model_.vectors.reshape([int(model_.vectors.size / 3), 3]), axis=0)

    # Create annotations for every unique vertex in order of occurrence in model.
    annotations = {"vertex_annotations": [], "vertex_counts": defaultdict(int), "feature_counts": defaultdict(int)}
    for unique_vertex in unique_vertices:
        found = False
        for feature_kind, feature_vertices in feature_vertices_map:
            if tuple(unique_vertex) in feature_vertices:
                annotations["vertex_annotations"].append(FEATURE_MAP[feature_kind]["id"])
                annotations["vertex_counts"][FEATURE_MAP[feature_kind]["id"]] += 1
                found = True
                break

        if found is False:
            # Add additional label (None/Background).
            annotations["vertex_annotations"].append(len(FEATURE_MAP.keys()))
            annotations["vertex_counts"][str(len(FEATURE_MAP.keys()))] += 1

    for feature_kind, feature_vertices in feature_vertices_map:
        if len(feature_vertices) > 0:
            annotations["feature_counts"][FEATURE_MAP[feature_kind]["id"]] += 1

    with open(f"{PATH_PREFIX}/output/annotations.json", "w") as file:
        file.write(json.dumps(annotations, indent=4))

    export_point_cloud("model")
    delete_directory(f"{PATH_PREFIX}/tmp")

    # Only needed when using the Blender UI for visualization purposes.
    highlight_vertices(model, all_feature_vertices)


main()
