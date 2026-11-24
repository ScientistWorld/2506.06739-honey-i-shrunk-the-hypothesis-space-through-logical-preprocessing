set -e

cd /home/user

python -m py_compile eval/evaluate_outputs.py eval/train/evaluate_outputs.py eval/test/evaluate_outputs.py
bash scripts/reproduce.sh
python validate.py --compare
bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
