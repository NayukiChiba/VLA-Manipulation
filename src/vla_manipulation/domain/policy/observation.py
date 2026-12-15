"""LIBERO 双视角策略的固定输入输出约定，维度与已发布权重一致。"""

from math import prod

# 顺序固定为外部相机、腕部相机，服务和训练数据共享该顺序。
CAMERAS = ("observation.images.image", "observation.images.image2")
RGB_SHAPE = (256, 256, 3)
RGB_BYTES = prod(RGB_SHAPE)
STATE_DIM = 8
ACTION_DIM = 7
