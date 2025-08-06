"""Python script to generate a dataset of wall point cloud models."""

import json
import os
import shutil
import subprocess

PATH_PREFIX = ""  # TODO: Set output path prefix. generate_model.py script must be located here.
TARGET_DIR = ""  # TODO: Set output directory within path prefix.
BLENDER_PATH = ""  # TODO: Set path to blender executable.

NUM_MODELS = 10  # Number of models to generate.
ATTEMPTS = 20  # Number of attempts for model creation. Creation may fail due to random parameters.
TIMEOUT = 30  # Timeout for model creation.

# --debug redirects Blender print() output to output.stdout.
BLENDER_COMMAND = [BLENDER_PATH, "--background", "--debug", "--python", f"{PATH_PREFIX}/generate_model.py"]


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


def main():
    """Main entrypoint of this script."""
    delete_directory(f"{PATH_PREFIX}/{TARGET_DIR}")
    create_directory(f"{PATH_PREFIX}/{TARGET_DIR}")

    annotations_run = {}
    for iteration in range(1, NUM_MODELS + 1):
        print(iteration)
        for attempt in range(ATTEMPTS):
            try:
                # Timeout needed as model creation can take very long in rare cases.
                output = subprocess.run(BLENDER_COMMAND, timeout=TIMEOUT, capture_output=True)
            except subprocess.TimeoutExpired:
                print(f"\tAttempt {attempt + 1} failed because of timeout!")
                if attempt < ATTEMPTS - 1:
                    continue
                else:
                    raise Exception("All attempts failed!")

            # Process does not return non-zero exit code if Exception is raised. Thus, check output.
            # Debug print() and Blender output: output.stdout.decode("utf-8")
            if "Exception" in output.stderr.decode("utf-8"):
                print(f"\tAttempt {attempt + 1} failed because of Exception!")
                if attempt < ATTEMPTS - 1:
                    continue
                else:
                    raise Exception("All attempts failed!")

            if os.path.exists(f"{PATH_PREFIX}/output/model.stl") and os.path.exists(f"{PATH_PREFIX}/output/model.ply"):
                shutil.move(f"{PATH_PREFIX}/output/model.stl", f"{PATH_PREFIX}/{TARGET_DIR}/{iteration}.stl")
                shutil.move(f"{PATH_PREFIX}/output/model.ply", f"{PATH_PREFIX}/{TARGET_DIR}/{iteration}.ply")
                with open(f"{PATH_PREFIX}/output/annotations.json", "r") as annotations_json:
                    annotations = json.loads(annotations_json.read())
                    annotations_run[str(iteration)] = annotations
            else:
                continue
            break

    with open(f"{PATH_PREFIX}/{TARGET_DIR}/annotations.json", "w") as annotations_run_json:
        annotations_run_json.write(json.dumps(annotations_run, indent=4))

    delete_directory(f"{PATH_PREFIX}/output")


main()
