# Virtual File System

A simulated file system with a desktop interface. University team project for an operating systems course.

**Stack:** Python, Tkinter

## Features

- Inodes and fixed-size disk blocks
- Create, read, write and delete files and directories
- Read, write and execute permissions per owner, with a root user
- Save and load the whole file system

## Run it

You need Python 3 with Tkinter and no extra packages.

```bash
python file_system_gui.py       # desktop interface
python file_system_module.py    # text menu
```

Only load saved files that you created yourself, because they use Python's `pickle` format.
