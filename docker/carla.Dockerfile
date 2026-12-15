# CARLA 0.9.16 のサーバーに、追加の地図(Town06・Town07 など)を足した image。
# 学習の経路(leaderboard/data/routes_training.xml)の Town06 の 10 本に要る。公式の image には入っていない。
#
# 追加の地図 = https://downloads.carlasim.com/Linux/AdditionalMaps_0.9.16.tar.gz(14,818,817,800 B。
#   出典 = CARLA の 0.9.16 のリリースの記載 https://github.com/carla-simulator/carla/releases/tag/0.9.16)
# 作り方(リポジトリの最上位で。<フォルダ> = 上の tar.gz を置いたフォルダ):
#   docker build -t carla:0.9.16-additional-maps --build-context maps=<フォルダ> -f docker/carla.Dockerfile docker
# 起動(例。画面なし・GPU で描く):
#   docker run -d --rm --gpus all --net=host -e NVIDIA_DRIVER_CAPABILITIES=all \
#     -v /usr/share/vulkan/icd.d/nvidia_icd.json:/usr/share/vulkan/icd.d/nvidia_icd.json:ro \
#     -v /usr/share/glvnd/egl_vendor.d/10_nvidia.json:/usr/share/glvnd/egl_vendor.d/10_nvidia.json:ro \
#     carla:0.9.16-additional-maps ./CarlaUE4.sh -RenderOffScreen -nosound -carla-rpc-port=2000 -carla-secondary-port=2005
#   - 2 つの -v: image の中に NVIDIA の Vulkan と EGL の登録のファイルが無く、渡さないと GPU を使わずに CPU で描く(遅い)
#   - -carla-secondary-port: 0.9.16 のサーバーは既定で「接続のポート + 2」を使い、LangProp の交通の管理の部品
#     (同じく「接続のポート + 2」)とぶつかる → 別の番号に移す
FROM carlasim/carla:0.9.16
# 公式の ImportAssets.sh と同じ展開(Import/ の tar.gz を、CARLA の最上位で tar --keep-newer-files -xvf)。
# 最上位のフォルダ /workspace の持ち主が root なので、root で展開する(地図は読むだけなので、持ち主はそのまま)
USER root
RUN --mount=type=bind,from=maps,source=AdditionalMaps_0.9.16.tar.gz,target=/tmp/AdditionalMaps_0.9.16.tar.gz \
    tar --keep-newer-files -xzf /tmp/AdditionalMaps_0.9.16.tar.gz -C /workspace
USER carla
