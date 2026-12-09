"""Where a project stands. python run.py status <project-dir>"""
import argparse

from ftm import project


def main(argv=None):
    parser = argparse.ArgumentParser(description="Where a project stands.")
    parser.add_argument("project")
    args = parser.parse_args(argv)
    name, todo = project.stage(args.project)
    print(f"stage: {name}\nnext: {todo}")


if __name__ == "__main__":
    main()
