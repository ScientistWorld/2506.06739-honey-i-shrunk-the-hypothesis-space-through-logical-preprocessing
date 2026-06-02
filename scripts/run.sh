set -e

cd /home/user

python -m py_compile eval/train/evaluate_outputs.py eval/test/evaluate_outputs.py
bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
