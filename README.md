# test1

A small test repository.

## Overview

`test1` is a sandbox repository holding a sample text file and small Python
tools, each with its own unit tests.

## Structure

- `README.md`: this file.
- `.gitignore`: files and directories Git should not track.
- `test.txt`: a sample text file.
- `tools/`: small Python command line tools, one package per directory, each
  with its tests next to the code.

## Running Tests

Run every unit test from the repository root with:

```bash
python3 -m unittest discover
```
