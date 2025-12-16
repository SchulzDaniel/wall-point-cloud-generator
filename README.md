# Wall Point Cloud Generator

[![versions](https://img.shields.io/badge/python-3.11-1c88ed.svg)](https://www.python.org/downloads/release/python-3110/)
![code-style](https://img.shields.io/badge/code%20style-black-black)
[![pydocstyle](https://img.shields.io/badge/pydocstyle-enabled-edea1c)](http://www.pydocstyle.org/en/stable/)

This repository contains the data generation framework used in the publication [A Generalizable Design-to-Manufacturing Approach
for Automated Timber Wall Construction](https://ieeexplore.ieee.org/document/11277608) at the ICECCME 2025 conference.


## Prerequisites
* Blender
  * Tested Versions:
    * 4.1
      * Install dependencies within Blender Python environment. Restart required.
        * Ubuntu ```/snap/blender/current/4.1/python/bin/python3.11 -m pip install <module>```
        * Mac ```/Applications/Blender.app/Contents/Resources/4.4/python/bin/python3.11 -m pip install <module>```
        * Please note: Some modules may conflict with the integrated NumPy version used in Blender. Use an older version of Blender if this case occurs.
    * 4.4
      * No need to install dependencies via command line. Just use pip in-code.


## Generating a Single Model

In the following, the process to generate a single model within the Blender UI is described.  
After Blender setup, the application should be launched and a new environment ("General") should be created.  
You can validate this if you see a simple cube in the editor window. Next, follow these steps to create a model:

1. Move to the "Scripting" tab
2. Click on "Text" and load the `generate_model.py` script.
3. Make sure to set the `PATH_PREFIX` variable to a base directory for output file creation. 
4. Hit the "Run" Button to generate point cloud data. Feature vertices will be highlighted in the editor window and the model data along with annotations can be found under `$PATH_PREFIX/output`.

In the annotations, the label id is referenced by index position of the coordinates. A label id of "3" means "Background".

<img src="docs/blender.png" alt="image" style="width:1000px;height:auto;">

### Example

Here is an output example of a resulting wall model in the Blender UI. Feature vertices are highlighted.  
During export, the model faces will be omitted and only the model vertices will be written to a PLY file.

<img src="docs/blender-output.png" alt="image" style="width:800px;height:auto;">

## Generating a Dataset

Generating a dataset is achieved using the prepared python script `generate_dataset.py`.  
It is a wrapper for the `generate_model.py` script and enables invocation from a headless server, without the Blender UI.  
Possible errors during model creation, for example due to illegal random coordinates, are handled via a retry mechanism.  
Please pay attention to global variables within the scripts first!


## BibTex
```
@INPROCEEDINGS{11277608,
  author={Schulz, Daniel and Böhm, Stefan Andreas and Riß, Fabian},
  booktitle={2025 5th International Conference on Electrical, Computer, Communications and Mechatronics Engineering (ICECCME)}, 
  title={A Generalizable Design-to-Manufacturing Approach for Automated Timber Wall Construction}, 
  year={2025},
  volume={},
  number={},
  pages={1-6},
  keywords={Point cloud compression;Three-dimensional displays;Semantic segmentation;Production;Machining;Graph neural networks;Reliability;Robots;Sorting;Synthetic data;Design-to-Manufacturing;Machining Feature Analysis;Graph Neural Networks;Wood Construction},
  doi={10.1109/ICECCME64568.2025.11277608}}
```
