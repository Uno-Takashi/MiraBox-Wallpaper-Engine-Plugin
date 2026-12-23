# Repository Coverage

[Full report](https://htmlpreview.github.io/?https://github.com/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin/blob/python-coverage-comment-action-data/htmlcov/index.html)

| Name                                                                |    Stmts |     Miss |   Branch |   BrPart |   Cover |   Missing |
|-------------------------------------------------------------------- | -------: | -------: | -------: | -------: | ------: | --------: |
| src/wallpaper\_controls/adapters/audio/windows.py                   |       94 |        3 |       20 |        0 |     97% |     26-29 |
| src/wallpaper\_controls/adapters/cli/app.py                         |      131 |        2 |       44 |        0 |     99% |   136-137 |
| src/wallpaper\_controls/adapters/simulator/engine.py                |      141 |        0 |       26 |        2 |     99% |105-\>108, 214-\>exit |
| src/wallpaper\_controls/adapters/streamdock/actions/base.py         |       99 |        1 |       16 |        0 |     99% |       118 |
| src/wallpaper\_controls/adapters/streamdock/actions/command\_key.py |       40 |        0 |        6 |        1 |     98% |   43-\>46 |
| src/wallpaper\_controls/adapters/streamdock/presenter.py            |       95 |        0 |       38 |        1 |     99% | 103-\>105 |
| src/wallpaper\_controls/adapters/streamdock/runtime/logger.py       |       84 |        2 |       20 |        1 |     97% |38-39, 95-\>97 |
| src/wallpaper\_controls/adapters/wallpaper\_engine/files.py         |       96 |        6 |       18 |        0 |     95% |120-121, 127-128, 137-138 |
| src/wallpaper\_controls/adapters/wallpaper\_engine/install.py       |      102 |        1 |       48 |        3 |     97% |61, 77-\>79, 98-\>97 |
| src/wallpaper\_controls/application/volume.py                       |      137 |        1 |       26 |        2 |     98% |87-\>exit, 97 |
| src/wallpaper\_controls/application/watcher.py                      |      144 |        2 |       24 |        0 |     99% |   138-139 |
| **TOTAL**                                                           | **2462** |   **18** |  **554** |   **10** | **99%** |           |

38 files skipped due to complete coverage.


## Setup coverage badge

Below are examples of the badges you can use in your main branch `README` file.

### Direct image

[![Coverage badge](https://raw.githubusercontent.com/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin/python-coverage-comment-action-data/badge.svg)](https://htmlpreview.github.io/?https://github.com/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin/blob/python-coverage-comment-action-data/htmlcov/index.html)

This is the one to use if your repository is private or if you don't want to customize anything.

### [Shields.io](https://shields.io) Json Endpoint

[![Coverage badge](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin/python-coverage-comment-action-data/endpoint.json)](https://htmlpreview.github.io/?https://github.com/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin/blob/python-coverage-comment-action-data/htmlcov/index.html)

Using this one will allow you to [customize](https://shields.io/endpoint) the look of your badge.
It won't work with private repositories. It won't be refreshed more than once per five minutes.

### [Shields.io](https://shields.io) Dynamic Badge

[![Coverage badge](https://img.shields.io/badge/dynamic/json?color=brightgreen&label=coverage&query=%24.message&url=https%3A%2F%2Fraw.githubusercontent.com%2FUno-Takashi%2FMiraBox-Wallpaper-Engine-Plugin%2Fpython-coverage-comment-action-data%2Fendpoint.json)](https://htmlpreview.github.io/?https://github.com/Uno-Takashi/MiraBox-Wallpaper-Engine-Plugin/blob/python-coverage-comment-action-data/htmlcov/index.html)

This one will always be the same color. It won't work for private repos. I'm not even sure why we included it.

## What is that?

This branch is part of the
[python-coverage-comment-action](https://github.com/marketplace/actions/python-coverage-comment)
GitHub Action. All the files in this branch are automatically generated and may be
overwritten at any moment.