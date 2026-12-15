#!/usr/bin/env bash
. settings.sh
# CARLA 0.9.16(このフォークの既定): carla の本体は pip の carla==0.9.16。ここでは付属の運転の部品(agents)の場所だけを足す
export PYTHONPATH=${CARLA916_ROOT}/PythonAPI/carla/:${SCENARIO_RUNNER_ROOT}:${LEADERBOARD_ROOT}:${ROOT}/src/
# 元(CARLA 0.9.10。Python 3.7 の egg):
# export PYTHONPATH=${CARLA910_ROOT}/PythonAPI/carla/:${SCENARIO_RUNNER_ROOT}:${LEADERBOARD_ROOT}:${CARLA910_EGG_PATH}:${ROOT}/src/
