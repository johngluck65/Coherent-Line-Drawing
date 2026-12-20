# Coherent Line Drawing

[![C/C++ CI](https://github.com/SSARCandy/Coherent-Line-Drawing/workflows/C/C++%20CI/badge.svg)](https://github.com/SSARCandy/Coherent-Line-Drawing/actions)
[![Build Status](https://travis-ci.org/SSARCandy/Coherent-Line-Drawing.svg?branch=master)](https://travis-ci.org/SSARCandy/Coherent-Line-Drawing)
[![codecov](https://codecov.io/gh/SSARCandy/Coherent-Line-Drawing/branch/master/graph/badge.svg)](https://codecov.io/gh/SSARCandy/Coherent-Line-Drawing)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://github.com/SSARCandy/Coherent-Line-Drawing/blob/master/LICENSE)


This project implemented a non-photorealistic rendering technique presented by Kang et al, that can automatically generates a line drawing from a photograph. This project provide an easy-to-use, real-time interactive graphic user interface system.


- [Original academic paper](http://citeseerx.ist.psu.edu/viewdoc/download?doi=10.1.1.108.559&rep=rep1&type=pdf)
- [Introduction in Chinese](https://ssarcandy.tw/2017/06/26/Coherent-Line-Drawing/)

![demo](./demo/4.jpg)

## WebGL Version (run in browser)

**[Live demo](https://ssarcandy.github.io/Coherent-Line-Drawing/webgl/)** — a GPU port of the full pipeline running entirely in the browser, no installation required. Every stage runs as a WebGL2 fragment shader, so all parameters update in real time. See [`webgl/`](./webgl/) for details.

## Workflow (Youtube)

<a href="http://www.youtube.com/watch?feature=player_embedded&v=48fTXKUTM-8
" target="_blank"><img src="http://img.youtube.com/vi/48fTXKUTM-8/0.jpg" 
alt="Coherent Line Drawing" width="800" border="10" /></a>


## Build

### Requirement

- C++ 17
- CMake
- OpenCV 4
- WxWidget 3 (not required for cmd application)
- Boost (not required for gui application)

_If you prefer C++ 11 version, there is a branch called [cpp11](https://github.com/SSARCandy/Coherent-Line-Drawing/tree/cpp11), the function is equivalent._  

It should work fine in Windows/Linux/MacOS.  
I provided some scripts that can use in Linux:


```sh
# Usage: build.sh [options]
# Options:
#   -c, --clean       Clean build
#   -d, --debug       Build with debug mode
#   -j, --jobs        Use N cores to build
$ ./build.sh

# Usage: linter.sh [options]
# Check code style
# Options:
#   -i                In-place format
$ ./linter.sh
```

### Command Line Version

I provide another command line application that can directly use without graphic interface, the entry point is `src/cmd.cpp`. The options is list as following, also you can refer to `./test.sh` to see how to use:

```sh
# Coherent-Line-Drawing Options:
#   -h [ --help ]            Help message
#   -s [ --src ] arg         Source image path
#   -o [ --output ] arg      Output image path
#   --ETF_kernel arg (=5)    ETF kernel size
#   --ETF_iter arg (=1)      Refining n times ETF
#   --CLD_iter arg (=1)      Iterate n times FDoG
#   --sigma_c arg (=1)       Line width
#   --sigma_m arg (=3)       Degree of coherence
#   --rho arg (=0.997)       Noise
#   --tau arg (=0.8)         Thresholding
```

### SVG Export for Pen Plotters

The C++ program still generates the original raster CLD image. A separate Python
post-processing utility converts that image into SVG paths for pen plotting:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r scripts/requirements-svg.txt

./build/cld --src ./data/fingerprint.jpg --output output.png
python scripts/raster_to_svg.py output.png output.svg
```

The exporter thresholds the raster, removes tiny connected components,
skeletonizes strokes, traces connected paths, simplifies them, and greedily
orders paths to reduce pen-up travel. It does not change the CLD generator.
Defaults assume dark lines on a light background. Tune `--threshold`,
`--min-area`, `--min-length`, and `--simplify` for each image. This is an
initial vectorization pass: junctions can still create short branches, and
path ordering is a simple nearest-endpoint heuristic rather than a globally
optimal plotter route.

See `python scripts/raster_to_svg.py --help` for all options.

### Pre-Build GUI Version

You can download pre-build version at [here](https://github.com/SSARCandy/Coherent-Line-Drawing/releases).  
Including Windows and macOS versions.

**Screenshots**

![demo](./demo/1.jpg)
![demo](./demo/2.jpg)
![demo](./demo/3.jpg)
