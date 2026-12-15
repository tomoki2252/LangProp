# LangProp の運転の部品(評価・手本でのデータ集め・学習)を動かす側。CARLA 0.9.16 のクライアント(Python 3.10)。
# CARLA のサーバーは別に動かす(carlasim/carla:0.9.16、または docker/carla.Dockerfile = 追加の地図つき)。
#
# 作り方(リポジトリの最上位で):
#   docker build -t langprop-client:carla0916 -f docker/client.Dockerfile docker
# 使い方(例 = 試験の経路で、学習済みのコードを評価。-t は要る = 経路ごとの「止めるなら Enter」の待ちが端末を求める):
#   docker run --rm -t --net=host -e PORT=2000 -e POLICY_CKPT=/work/LangProp/checkpoints/<名前>/predict_speed_and_steering \
#     -v $PWD:/work/LangProp -w /work/LangProp langprop-client:carla0916 \
#     bash -c ". ./scripts/set_testing.sh && bash scripts/data_collect/lmdrive_eval.sh"
#   (carla/916 は、この image の中の /opt/carla を指すリンク。無ければ作る: ln -sfn /opt/carla carla/916)
FROM carlasim/carla:0.9.16 AS carla

FROM python:3.10-slim
# CARLA に付属の運転の部品(agents)。carla の本体は pip の carla==0.9.16
COPY --from=carla /workspace/PythonAPI/carla/agents /opt/carla/PythonAPI/carla/agents
# opencv-python-headless 4.5 が libglib を読む
RUN apt-get update && apt-get install -y --no-install-recommends libglib2.0-0 && rm -rf /var/lib/apt/lists/*
COPY requirements_carla0916.txt /tmp/requirements_carla0916.txt
RUN pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu -r /tmp/requirements_carla0916.txt \
 && pip install --no-cache-dir --no-deps carla-birdeye-view==1.1.1
