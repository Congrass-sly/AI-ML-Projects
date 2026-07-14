import os
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Conv2D, MaxPooling2D, Flatten, Dense, Dropout, BatchNormalization
from tensorflow.keras.callbacks import ModelCheckpoint, ReduceLROnPlateau, EarlyStopping
from tensorflow.keras.optimizers import Adam
from src.config import *
from src.data_loader import get_data_generators
from utils import plot_training_history, visualize_model

def train_model():
    # 轻量模型 + 强正则化 → 解决过拟合
    model = Sequential([
        Conv2D(32, (3,3), activation="relu", input_shape=(*IMAGE_SIZE, IMAGE_CHANNELS)),
        MaxPooling2D((2,2)),

        Conv2D(64, (3,3), activation="relu"),
        MaxPooling2D((2,2)),

        Conv2D(128, (3,3), activation="relu"),
        MaxPooling2D((2,2)),

        Flatten(),
        Dense(128, activation="relu"),
        Dropout(0.6),  # 增强Dropout
        Dense(1, activation="sigmoid")
    ])

    model.compile(
        optimizer=Adam(learning_rate=LEARNING_RATE),
        loss="binary_crossentropy",
        metrics=["accuracy"]
    )

    train_gen, val_gen, test_gen = get_data_generators()

    # 早停！一旦过拟合立刻停止，恢复最佳权重
    early_stop = EarlyStopping(
        monitor="val_loss",
        patience=2,          # 最多下降2轮就停
        restore_best_weights=True
    )

    checkpoint = ModelCheckpoint(
        MODEL_PATH,
        monitor="val_accuracy",
        save_best_only=True
    )

    reduce_lr = ReduceLROnPlateau(
        monitor="val_loss",
        factor=0.5,
        patience=1,
        min_lr=1e-5
    )

    # 训练
    history = model.fit(
        train_gen,
        validation_data=val_gen,
        epochs=EPOCHS,
        batch_size=BATCH_SIZE,
        callbacks=[checkpoint, early_stop, reduce_lr]
    )

    plot_training_history(history)
    visualize_model(model)

    print("\n✅ 模型训练完成，最优模型已保存至：", MODEL_PATH)