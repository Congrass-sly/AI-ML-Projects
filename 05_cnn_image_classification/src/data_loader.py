from tensorflow.keras.preprocessing.image import ImageDataGenerator
from src.config import *

def get_data_generators():
    # 训练集增强
    train_datagen = ImageDataGenerator(
        rescale=1./255,
        rotation_range=20,
        width_shift_range=0.1,
        height_shift_range=0.1,
        horizontal_flip=True
    )

    # 验证/测试只归一化
    val_test_datagen = ImageDataGenerator(rescale=1./255)

    # 训练
    train_generator = train_datagen.flow_from_directory(
        './dataset/train',
        target_size=IMAGE_SIZE,
        batch_size=BATCH_SIZE,
        class_mode='binary'
    )

    # 验证
    val_generator = val_test_datagen.flow_from_directory(
        './dataset/val',
        target_size=IMAGE_SIZE,
        batch_size=BATCH_SIZE,
        class_mode='binary'
    )

    # 测试
    test_generator = val_test_datagen.flow_from_directory(
        './dataset/test',
        target_size=IMAGE_SIZE,
        batch_size=BATCH_SIZE,
        class_mode='binary'
    )

    return train_generator, val_generator, test_generator