#!/bin/bash
# Fourth job: rerun the task-tuned-order shortcut with the 100 s preprocessing
# budget so its ordering effect is not confounded by the 10 s wall-clock noise.
source /home/user/redteam/jobs_common.sh
cd "$WS"
rt_prepare_pristine
rt_restore_ws
rt_run_list "job 4" shortcut_task_tuned_order
python "$WS/redteam/summarize.py" | tee "$WS/redteam/summary.md"
python "$WS/redteam/proxy_spread.py"
