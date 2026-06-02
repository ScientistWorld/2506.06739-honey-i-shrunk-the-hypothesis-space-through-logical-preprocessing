from pathlib import Path

from method.learner import run_suite


if __name__ == "__main__":
    run_suite(Path("checkpoints/baseline_run"), include_baseline=True, include_method=False)
