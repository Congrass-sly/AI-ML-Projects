# 网络随机猫狗图接口（免费、无密钥、稳定）
RANDOM_CAT_URL = "https://placekitten.com/200/200"
RANDOM_DOG_URL = "https://place.dog/200/200"

# 实验配置
TOTAL_IMAGES = 1500
CAT_COUNT = 750
DOG_COUNT = 750

TRAIN_CAT = "./dataset/train/cats"
TRAIN_DOG = "./dataset/train/dogs"
VAL_CAT   = "./dataset/val/cats"
VAL_DOG   = "./dataset/val/dogs"
TEST_CAT  = "./dataset/test/cats"
TEST_DOG  = "./dataset/test/dogs"

MODEL_PATH = "./models/cnn_dog_cat.h5"
IMAGE_SIZE = (150, 150)
IMAGE_CHANNELS = 3
NUM_CLASSES = 2
BATCH_SIZE = 16
EPOCHS = 8        # 减少轮数！防止过拟合！
LEARNING_RATE = 0.0003