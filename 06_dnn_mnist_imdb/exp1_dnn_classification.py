"""
实验1: 基于深度神经网络的图像/文本分类方法
============================================
Part A: MNIST手写数字分类 (DNN, 目标98%+)
Part B: IMDB电影评论情感分类 (DNN, 目标88%+)
"""
import numpy as np
import matplotlib.pyplot as plt
import tensorflow as tf
from tensorflow.keras import layers, models, optimizers, losses, callbacks, datasets, utils
from sklearn.metrics import classification_report, confusion_matrix
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

# ============================================================
# Part A: MNIST 手写数字分类
# ============================================================
print('='*60)
print('Part A: MNIST 手写数字分类 (DNN)')
print('='*60)

# 1. 加载数据
(x_train, y_train), (x_test, y_test) = datasets.mnist.load_data()
print(f'训练集: {x_train.shape}, 测试集: {x_test.shape}')

# 2. 数据预处理
# 归一化到[0,1] + 展平为向量
x_train = x_train.astype('float32') / 255.0
x_test = x_test.astype('float32') / 255.0
x_train_flat = x_train.reshape(-1, 784)
x_test_flat = x_test.reshape(-1, 784)
print(f'展平后: {x_train_flat.shape}')

# One-hot编码标签
y_train_cat = utils.to_categorical(y_train, 10)
y_test_cat = utils.to_categorical(y_test, 10)

# 划分验证集
from sklearn.model_selection import train_test_split
x_tr, x_val, y_tr, y_val = train_test_split(
    x_train_flat, y_train_cat, test_size=0.1, random_state=42)

# 3. 构建DNN模型
def build_mnist_model(hidden_units=[256, 128], dropout_rate=0.3):
    model = models.Sequential(name='MNIST_DNN')
    # 输入层 -> 第一隐藏层
    model.add(layers.Dense(hidden_units[0], activation='relu', input_shape=(784,)))
    model.add(layers.Dropout(dropout_rate))
    # 第二隐藏层
    for units in hidden_units[1:]:
        model.add(layers.Dense(units, activation='relu'))
        model.add(layers.Dropout(dropout_rate))
    # 输出层
    model.add(layers.Dense(10, activation='softmax'))
    return model

model_mnist = build_mnist_model([512, 256, 128], dropout_rate=0.2)
model_mnist.compile(
    optimizer=optimizers.Adam(learning_rate=0.001),
    loss='categorical_crossentropy',
    metrics=['accuracy']
)
model_mnist.summary()

# 4. 训练
print('Training MNIST DNN...')
history_mnist = model_mnist.fit(
    x_tr, y_tr,
    validation_data=(x_val, y_val),
    epochs=20, batch_size=128,
    callbacks=[
        callbacks.EarlyStopping(patience=3, restore_best_weights=True),
        callbacks.ReduceLROnPlateau(factor=0.5, patience=2)
    ],
    verbose=1
)

# 5. 评估
test_loss, test_acc = model_mnist.evaluate(x_test_flat, y_test_cat, verbose=0)
print(f'\nMNIST Test Accuracy: {test_acc:.4f}')

y_pred_mnist = model_mnist.predict(x_test_flat).argmax(axis=1)
print(classification_report(y_test, y_pred_mnist))

# 6. 可视化
fig, axes = plt.subplots(2, 3, figsize=(15, 10))

# Loss曲线
axes[0,0].plot(history_mnist.history['loss'], label='train')
axes[0,0].plot(history_mnist.history['val_loss'], label='val')
axes[0,0].set_title('MNIST Loss'); axes[0,0].legend(); axes[0,0].grid(alpha=0.3)

# Accuracy曲线
axes[0,1].plot(history_mnist.history['accuracy'], label='train')
axes[0,1].plot(history_mnist.history['val_accuracy'], label='val')
axes[0,1].set_title('MNIST Accuracy'); axes[0,1].legend(); axes[0,1].grid(alpha=0.3)

# 混淆矩阵
cm_mnist = confusion_matrix(y_test, y_pred_mnist)
sns.heatmap(cm_mnist, annot=True, fmt='d', cmap='Blues', ax=axes[0,2])
axes[0,2].set_title(f'MNIST Confusion Matrix (Acc={test_acc:.3f})')
axes[0,2].set_xlabel('Predicted'); axes[0,2].set_ylabel('True')

# 预测示例
for i in range(3):
    idx = np.random.randint(0, len(x_test))
    axes[1,i].imshow(x_test[idx], cmap='gray')
    pred = model_mnist.predict(x_test_flat[idx:idx+1]).argmax()
    axes[1,i].set_title(f'True={y_test[idx]}, Pred={pred}', fontsize=14)
    axes[1,i].axis('off')

plt.tight_layout()
plt.savefig('mnist_results.png', dpi=150)
plt.close()
print('图表已保存: mnist_results.png')

# ============================================================
# Part B: IMDB 电影评论情感分类
# ============================================================
print('\n' + '='*60)
print('Part B: IMDB 电影评论情感分类 (DNN)')
print('='*60)

# 1. 加载数据 (选取前10000常用词)
max_features = 10000
maxlen = 500
(x_train_imdb, y_train_imdb), (x_test_imdb, y_test_imdb) = datasets.imdb.load_data(num_words=max_features)
print(f'训练集: {len(x_train_imdb)}, 测试集: {len(x_test_imdb)}')

# 2. 数据预处理: padding
x_train_imdb = tf.keras.preprocessing.sequence.pad_sequences(x_train_imdb, maxlen=maxlen)
x_test_imdb = tf.keras.preprocessing.sequence.pad_sequences(x_test_imdb, maxlen=maxlen)
print(f'Padding后: {x_train_imdb.shape}')

# 划分验证集
x_tr_imdb, x_val_imdb, y_tr_imdb, y_val_imdb = train_test_split(
    x_train_imdb, y_train_imdb, test_size=0.2, random_state=42)

# 3. 构建模型
def build_imdb_model(hidden_units=[256, 128], dropout_rate=0.5):
    model = models.Sequential(name='IMDB_DNN')
    # Embedding层: 将词ID映射为稠密向量
    model.add(layers.Embedding(max_features, 128, input_length=maxlen))
    # 全局平均池化: 将变长序列转为定长向量
    model.add(layers.GlobalAveragePooling1D())
    # 隐藏层
    for units in hidden_units:
        model.add(layers.Dense(units, activation='relu'))
        model.add(layers.Dropout(dropout_rate))
    # 输出层: 二分类sigmoid
    model.add(layers.Dense(1, activation='sigmoid'))
    return model

model_imdb = build_imdb_model([256, 128, 64], dropout_rate=0.5)
model_imdb.compile(
    optimizer=optimizers.Adam(learning_rate=0.001),
    loss='binary_crossentropy',
    metrics=['accuracy']
)

# 4. 训练
print('Training IMDB DNN...')
history_imdb = model_imdb.fit(
    x_tr_imdb, y_tr_imdb,
    validation_data=(x_val_imdb, y_val_imdb),
    epochs=30, batch_size=256,
    callbacks=[
        callbacks.EarlyStopping(patience=4, restore_best_weights=True),
        callbacks.ReduceLROnPlateau(factor=0.5, patience=2)
    ],
    verbose=1
)

# 5. 评估
test_loss_i, test_acc_i = model_imdb.evaluate(x_test_imdb, y_test_imdb, verbose=0)
print(f'\nIMDB Test Accuracy: {test_acc_i:.4f}')

y_pred_imdb = (model_imdb.predict(x_test_imdb) > 0.5).astype(int).flatten()
print(classification_report(y_test_imdb, y_pred_imdb, target_names=['Negative','Positive']))

# 6. 可视化
fig, axes = plt.subplots(1, 3, figsize=(18, 5))

axes[0].plot(history_imdb.history['loss'], label='train')
axes[0].plot(history_imdb.history['val_loss'], label='val')
axes[0].set_title('IMDB Loss'); axes[0].legend(); axes[0].grid(alpha=0.3)

axes[1].plot(history_imdb.history['accuracy'], label='train')
axes[1].plot(history_imdb.history['val_accuracy'], label='val')
axes[1].set_title('IMDB Accuracy'); axes[1].legend(); axes[1].grid(alpha=0.3)

cm_imdb = confusion_matrix(y_test_imdb, y_pred_imdb)
sns.heatmap(cm_imdb, annot=True, fmt='d', cmap='Blues',
            xticklabels=['Neg','Pos'], yticklabels=['Neg','Pos'], ax=axes[2])
axes[2].set_title(f'IMDB Confusion (Acc={test_acc_i:.3f})')

plt.tight_layout()
plt.savefig('imdb_results.png', dpi=150)
plt.close()
print('图表已保存: imdb_results.png')

print('\n' + '='*60)
print(f'实验1完成! MNIST Acc={test_acc:.4f}, IMDB Acc={test_acc_i:.4f}')
print('='*60)
